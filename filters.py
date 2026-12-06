"""Ground-filtering algorithms, all implemented from scratch with numpy/scipy."""
import numpy as np
from scipy.ndimage import grey_opening, minimum_filter
from scipy.spatial import cKDTree

# ---------- preprocessing ----------
def remove_outliers(xyz, k=8, n_std=3.0, workers=1):
    """Gross-error removal on z: a point is noise if its z differs strongly from the median z of its k nearest XY
    neighbours. Threshold = max(n_std * 10 * MAD, 15 m), so only isolated spikes (birds, multipath) go; trees and
    buildings stay. Returns a boolean keep-mask. Clouds with fewer than 3 points are returned unchanged."""
    n = len(xyz)
    if n < 3:
        return np.ones(n, bool)
    k = min(k, n - 1)
    tree = cKDTree(xyz[:, :2])
    _, idx = tree.query(xyz[:, :2], k=k + 1, workers=workers)
    med = np.median(xyz[idx[:, 1:], 2], axis=1)
    resid = xyz[:, 2] - med
    mad = np.median(np.abs(resid - np.median(resid))) * 1.4826 + 1e-9
    return np.abs(resid) < max(n_std * 10 * mad, 15.0)

# ---------- helpers ----------
def _grid(xyz, cell):
    x0, y0 = xyz[:, 0].min(), xyz[:, 1].min()
    ix = ((xyz[:, 0] - x0) / cell).astype(int)
    iy = ((xyz[:, 1] - y0) / cell).astype(int)
    shape = (iy.max() + 1, ix.max() + 1)
    return ix, iy, shape

def _min_surface(xyz, ix, iy, shape):
    surf = np.full(shape, np.inf)
    np.minimum.at(surf, (iy, ix), xyz[:, 2])
    # fill empty cells with nearest filled value so morphology does not see infinities
    empty = ~np.isfinite(surf)
    if empty.any():
        from scipy.ndimage import distance_transform_edt
        _, (ri, ci) = distance_transform_edt(empty, return_indices=True)
        surf = surf[ri, ci]
    return surf

# ---------- 1. Progressive Morphological Filter (Zhang et al. 2003) ----------
def pmf(xyz, cell=1.0, max_window=33.0, slope=0.15, dh0=0.3, dh_max=3.0):
    """Repeatedly open the minimum-elevation raster with growing windows. A point is
    non-ground if it lies above the opened surface by more than a height threshold that
    grows with window size (steeper terrain => larger allowance)."""
    ix, iy, shape = _grid(xyz, cell)
    surf = _min_surface(xyz, ix, iy, shape)
    windows = [3]
    while windows[-1] * cell < max_window:
        windows.append(2 * windows[-1] - 1 if len(windows) < 3 else windows[-1] + 4)
    is_ground = np.ones(len(xyz), bool)
    prev, dh_prev = surf, dh0
    for w in windows:
        opened = grey_opening(prev, size=(w, w))
        dh_t = min(dh_max, dh0 + slope * (w - windows[0]) * cell) if w > windows[0] else dh0
        # cells whose height dropped by more than dh_t were object cells
        is_ground &= (xyz[:, 2] - opened[iy, ix]) <= dh_t
        prev = opened
    return is_ground, prev[iy, ix]          # also return the estimated terrain under every point

# ---------- 2. Slope-based filter (Vosselman 2000) ----------
def slope_filter_slow(xyz, radius=6.0, max_slope=0.35, tol=0.2):
    """Reference implementation (one Python loop per point). Kept only to test the fast version against."""
    tree = cKDTree(xyz[:, :2])
    is_ground = np.ones(len(xyz), bool)
    for s in range(0, len(xyz), 20000):
        nbrs = tree.query_ball_point(xyz[s:s + 20000, :2], r=radius)
        for i, nb in zip(range(s, min(s + 20000, len(xyz))), nbrs):
            nb = np.asarray(nb)
            d = np.hypot(*(xyz[nb, :2] - xyz[i, :2]).T)
            if np.any(xyz[i, 2] - xyz[nb, 2] > max_slope * d + tol):
                is_ground[i] = False
    return is_ground

def slope_filter(xyz, radius=6.0, max_slope=0.35, tol=0.2, chunk=10000):
    """A point is non-ground if some neighbour (within `radius` metres in XY) lies below it by more than
    max_slope * horizontal_distance + tol: the terrain cannot rise that steeply.
    Same result as slope_filter_slow, but all (point, neighbour) pairs of a chunk are handled as arrays."""
    tree = cKDTree(xyz[:, :2])
    is_ground = np.ones(len(xyz), bool)
    for s in range(0, len(xyz), chunk):
        sub = cKDTree(xyz[s:s + chunk, :2])
        pairs = sub.sparse_distance_matrix(tree, radius, output_type="ndarray")   # records (i, j, distance)
        i = pairs["i"].astype(np.int64) + s; j = pairs["j"]; d = pairs["v"]
        too_high = (xyz[i, 2] - xyz[j, 2]) > max_slope * d + tol
        is_ground[np.unique(i[too_high])] = False
    return is_ground


# ---------- 3. Probabilistic refinement: Markov Random Field solved with ICM ----------
def icm_refine(xyz, init_ground, terrain_est=None, k=8, sigma=0.3, beta=0.6, iters=6, nb=None, rounds=1):
    """Treat 'ground / non-ground' as a hidden label field (Markov Random Field).
    Unary term  : Gaussian likelihood of the point's height above the estimated terrain
                  (ground points should sit at ~0 residual; non-ground has a broad prior).
    Pairwise    : Potts model -- neighbouring points prefer the same label (strength beta; beta=0 means
                  every point is judged alone, with no help from its neighbours).
    ICM (Iterated Conditional Modes) greedily picks, for every point, the label with the
    lowest local energy given its neighbours, until labels stop changing.
    rounds > 1 : after each ICM pass the terrain is re-estimated from the NEW ground points and ICM runs again.
    nb         : optional precomputed (N, k) neighbour indices, to avoid recomputing them when scanning settings.
    terrain_est is accepted for backward compatibility but not used: the terrain under every point is
    re-estimated from the current ground labels (inverse-distance weighted mean of its 6 nearest ground
    points), which is self-consistent with the labels and, unlike the coarse morphological surface, not biased low on slopes."""
    if nb is None:
        _, nb = cKDTree(xyz[:, :2]).query(xyz[:, :2], k=k + 1)
        nb = nb[:, 1:]
    k = nb.shape[1]
    labels = init_ground.copy()
    for _ in range(rounds):
        if labels.sum() < 6:
            break
        g_tree = cKDTree(xyz[labels, :2])
        d, j = g_tree.query(xyz[:, :2], k=6)
        w = 1.0 / (d + 0.5) ** 2                                   # inverse-distance weights
        terr = (xyz[labels, 2][j] * w).sum(1) / w.sum(1)
        resid = xyz[:, 2] - terr
        e_ground = 0.5 * (resid / sigma) ** 2 + np.log(sigma)                 # -log N(resid;0,sigma)
        e_non = -np.log(0.5 / 15.0) * np.ones_like(resid)                     # flat prior over ~15 m
        e_non = np.where(resid > 0, e_non, e_non + 6.0)                       # points below terrain are unlikely objects
        for _ in range(iters):
            frac_ground = labels[nb].mean(1)
            E_g = e_ground + beta * k * (1 - frac_ground)
            E_n = e_non + beta * k * frac_ground
            new = E_g <= E_n
            if (new == labels).all():
                break
            labels = new
    return labels
