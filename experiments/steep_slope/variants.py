"""Experimental variants E1-E5 (see PREREG.md). With all options at their defaults refine_x / pmf_x are bit-identical to
agent.refine / filters.pmf (asserted in selftest). Nothing here is imported by production code."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import grey_opening
from filters import _grid, _min_surface

def _neighbours(d, j, select, adaptive_k):
    """Returns weight array (N, kq) with zeros for unused neighbours."""
    w = 1.0 / (d + 0.5) ** 2
    if select == "nearest" and not adaptive_k:
        return w[:, :6], j[:, :6], d[:, :6]
    if adaptive_k:
        k_i = np.where(d[:, 5] < 0.5, 12, np.where(d[:, 5] > 2.0, 4, 6)); mask = np.arange(d.shape[1])[None, :] < k_i[:, None]
        return w * mask, j, d
    raise AssertionError

def _balanced(xyz, tree_data, d, j, pts_xy):
    """3 sectors of 120 deg; take the 2 nearest per sector, fill with nearest remaining up to 6. d is sorted ascending."""
    N, kq = d.shape
    dx = tree_data[j] - pts_xy[:, None, :]; sector = (((np.arctan2(dx[..., 1], dx[..., 0]) + np.pi) / (2 * np.pi / 3)).astype(int)) % 3
    rank = np.zeros((N, kq), int)
    for s in range(3):
        m = sector == s; rank += np.where(m, np.cumsum(m, 1) - 1, 0)
    pos = np.arange(kq)[None, :]
    key = np.where(rank < 2, pos, 1000 + pos)                      # preferred: first two per sector, in distance order
    sel = np.argsort(key, 1)[:, :6]
    return np.take_along_axis(d, sel, 1), np.take_along_axis(j, sel, 1)

def terrain(xyz, labels, tmode="const", select="nearest", adaptive_k=False, lam=1.0, clip=1.0, workers=1):
    g_idx = np.where(labels)[0]; gxy = xyz[g_idx, :2]; tree = cKDTree(gxy)
    kq = 16 if select == "balanced" else (12 if adaptive_k else 6); kq = min(kq, len(g_idx))
    d, j = tree.query(xyz[:, :2], k=kq, workers=workers)
    if select == "balanced":
        d, j = _balanced(xyz, tree.data, d, j, xyz[:, :2]); w = 1.0 / (d + 0.5) ** 2
    else:
        w, j, d = _neighbours(d, j, select, adaptive_k)
    gz = xyz[g_idx, 2][j]
    const = (gz * w).sum(1) / w.sum(1)
    if tmode == "const":
        return const
    dxy = tree.data[j] - xyz[:, None, :2]
    A = np.concatenate([np.ones_like(dxy[..., :1]), dxy], axis=2)
    AtW = np.swapaxes(A, 1, 2) * w[:, None, :]
    M = AtW @ A; M[:, 1, 1] += lam; M[:, 2, 2] += lam; M[:, 0, 0] += 1e-9
    c = np.linalg.solve(M, AtW @ gz[..., None])[..., 0]
    plane = c[:, 0]
    if tmode == "plane_undamped": return plane            # (callers pass lam=1e-6 for the undamped variant)
    return const + np.clip(plane - const, -clip, clip)             # plane_damped

def refine_x(xyz, init_ground, nb, sigma=0.2, beta=0.1, rounds=5, iters=6, below_pen=6.0, workers=1,
             tmode="const", select="nearest", adaptive_k=False, lam=1.0, clip=1.0, converge=False, max_rounds=60, tol=1e-4, info=None, **_ignored):
    k = nb.shape[1]; labels = init_ground.copy(); n_rounds = 0; hist = []
    for _ in range(max_rounds if converge else rounds):
        if labels.sum() < 8: break
        terr = terrain(xyz, labels, tmode, select, adaptive_k, lam, clip, workers)
        resid = xyz[:, 2] - terr
        e_ground = 0.5 * (resid / sigma) ** 2 + np.log(sigma)
        e_non = -np.log(0.5 / 15.0) * np.ones_like(resid); e_non = np.where(resid > 0, e_non, e_non + below_pen)
        before = labels
        for _ in range(iters):
            frac_ground = labels[nb].mean(1)
            new = (e_ground + beta * k * (1 - frac_ground)) <= (e_non + beta * k * frac_ground)
            if (new == labels).all(): break
            labels = new
        n_rounds += 1; ch = float((labels != before).mean()); hist.append((float(labels.mean()), ch))
        if converge and ch < tol: break
    if info is not None: info["rounds_used"] = n_rounds; info["hist"] = hist
    return labels

def _pad_high(a, P, cell):
    if a.shape[0] < 6: s = 0.0
    else: s = float(np.clip(np.median((a[-3:].mean(0) - a[-6:-3].mean(0)) / 3.0), -cell, cell))
    return np.vstack([a, a[-1][None, :] + s * np.arange(1, P + 1)[:, None]])
def pad_linear(a, P, cell):
    a = _pad_high(a, P, cell); a = _pad_high(a[::-1], P, cell)[::-1]
    a = _pad_high(a.T, P, cell).T; a = _pad_high(a.T[::-1], P, cell)[::-1].T
    return a

def pmf_x(xyz, cell=1.0, max_window=33.0, slope=0.15, dh0=0.3, dh_max=3.0, pad=False):
    ix, iy, shape = _grid(xyz, cell); surf = _min_surface(xyz, ix, iy, shape)
    P = int(np.ceil(max_window / 2 / cell)) + 1
    if pad: surf = pad_linear(surf, P, cell); ix2, iy2 = ix + P, iy + P
    else: ix2, iy2 = ix, iy
    windows = [3]
    while windows[-1] * cell < max_window: windows.append(2 * windows[-1] - 1 if len(windows) < 3 else windows[-1] + 4)
    is_ground = np.ones(len(xyz), bool); prev = surf
    for w in windows:
        opened = grey_opening(prev, size=(w, w)); dh_t = min(dh_max, dh0 + slope * (w - windows[0]) * cell) if w > windows[0] else dh0
        is_ground &= (xyz[:, 2] - opened[iy2, ix2]) <= dh_t; prev = opened
    return is_ground, prev[iy2, ix2]

# variant registry: name -> (pmf kwargs, refine kwargs)
VARIANTS = {
    "B":   (dict(), dict()),
    "E1b": (dict(), dict(tmode="plane_undamped", lam=1e-6)),
    "E1c": (dict(), dict(tmode="plane_damped", lam=1.0, clip=1.0)),
    "E1d": (dict(), dict(tmode="plane_damped", lam=0.01, clip=1.0)),
    "E2":  (dict(pad=True), dict()),
    "E3":  (dict(), dict(select="balanced")),
    "E4":  (dict(), dict(adaptive_k=True)),
    "E5":  (dict(), dict(converge=True)),
    "E6":  (dict(), dict(e6=True)),
}

def classify_x(xyz, variant="B", cfg=None, info=None):
    """Same pipeline as pipeline.classify with default Config, with the variant plugged in. Returns ground mask over input points
    (+ terrain estimate from the final labels under all input points kept after outlier removal, for error analysis)."""
    from filters import remove_outliers
    pk, rk = VARIANTS[variant]; keep = remove_outliers(xyz); xc = xyz[keep]
    g0 = pmf_x(xc, **pk)[0]; _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    inf = {}
    if rk.get("e6"):
        from experiments.steep_slope.e6 import refine_e6; g = refine_e6(xc, g0, nb, info=inf)
    else: g = refine_x(xc, g0, nb, info=inf, **rk)
    out = np.zeros(len(xyz), bool); out[np.where(keep)[0][g]] = True
    tk = {k: v for k, v in rk.items() if k in ("tmode", "select", "adaptive_k", "lam", "clip")}
    terr = np.full(len(xyz), np.nan); terr[keep] = terrain(xc, g, **tk)
    if info is not None: info.update(inf, pmf_recall_all=float(g0.mean()))
    return out, terr

def selftest():
    import agent
    from filters import pmf, remove_outliers
    from lasio import read_txt
    for name in ("samp11", "samp51"):
        xyz, _ = read_txt(f"data/reference/{name}.txt"); keep = remove_outliers(xyz); xc = xyz[keep]
        a, ta = pmf(xc); b, tb = pmf_x(xc); assert (a == b).all() and np.array_equal(ta, tb)
        _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
        assert (agent.refine(xc, a, nb) == refine_x(xc, a, nb)).all()
    print("selftest ok: variant code with options off is bit-identical to production pmf/refine")
if __name__ == "__main__": selftest()
