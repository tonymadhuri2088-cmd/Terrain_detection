"""The terrain-estimation agent (MRF solved with ICM), with OPTIONAL variants that are all OFF by default.
With default options it is bit-identical to filters.icm_refine (checked in tests.py).

Options (each is one experiment in runs/):
  self_exclude : a ground-labelled point is not allowed to help estimate its own terrain height (A1)
  adapt_gain   : local slope-adaptive spread  sigma_i = sqrt(sigma^2 + (gain * slope_i * spacing_i)^2)       (A2)
  below_pen    : extra energy for objects 'below' the terrain (the baseline hard-codes 6.0)                    (A3)
"""
import numpy as np
from scipy.spatial import cKDTree


def _ground_terrain(xyz, labels, self_exclude=False, workers=1, want_slope=False):
    """Inverse-distance-weighted terrain height under every point from its 6 nearest ground points.
    Returns (terrain, slope, spacing); slope/spacing only when want_slope."""
    g_idx = np.where(labels)[0]
    tree = cKDTree(xyz[g_idx, :2])
    k = 7 if self_exclude else 6
    d, j = tree.query(xyz[:, :2], k=k, workers=workers)
    w = 1.0 / (d + 0.5) ** 2
    if self_exclude:
        rank = np.full(len(xyz), -1); rank[g_idx] = np.arange(len(g_idx))
        is_self = j == rank[:, None]                         # the point itself, if it is a ground point
        drop_last = ~is_self.any(1)                          # others: drop the farthest, so every row uses 6 neighbours
        w[is_self] = 0.0
        w[drop_last, -1] = 0.0
    gz = xyz[g_idx, 2][j]
    terr = (gz * w).sum(1) / w.sum(1)
    if not want_slope:
        return terr, None, None
    # local gradient of the ground around the point: weighted plane fit (ridge-damped), slope = |gradient|
    dx = tree.data[j] - xyz[:, None, :2]
    A = np.concatenate([np.ones_like(dx[..., :1]), dx], axis=2)
    AtW = np.swapaxes(A, 1, 2) * w[:, None, :]
    M = AtW @ A; M[:, 1, 1] += 1.0; M[:, 2, 2] += 1.0
    c = np.linalg.solve(M, AtW @ gz[..., None])[..., 0]
    slope = np.hypot(c[:, 1], c[:, 2])
    spacing = (d * (w > 0)).sum(1) / np.maximum((w > 0).sum(1), 1)
    return terr, slope, spacing


def refine(xyz, init_ground, nb, sigma=0.2, beta=0.1, rounds=5, iters=6,
           self_exclude=False, adapt_gain=0.0, below_pen=6.0, workers=1):
    """Iterate: terrain from current ground labels -> per-point energies -> ICM; `rounds` times."""
    k = nb.shape[1]
    labels = init_ground.copy()
    for _ in range(rounds):
        if labels.sum() < 8:
            break
        terr, slope, spacing = _ground_terrain(xyz, labels, self_exclude, workers, want_slope=adapt_gain > 0)
        resid = xyz[:, 2] - terr
        if adapt_gain > 0:
            sig = np.sqrt(sigma ** 2 + (adapt_gain * np.minimum(slope, 2.0) * spacing) ** 2)
        else:
            sig = sigma
        e_ground = 0.5 * (resid / sig) ** 2 + np.log(sig)
        e_non = -np.log(0.5 / 15.0) * np.ones_like(resid)
        e_non = np.where(resid > 0, e_non, e_non + below_pen)
        for _ in range(iters):
            frac_ground = labels[nb].mean(1)
            new = (e_ground + beta * k * (1 - frac_ground)) <= (e_non + beta * k * frac_ground)
            if (new == labels).all():
                break
            labels = new
    return labels
