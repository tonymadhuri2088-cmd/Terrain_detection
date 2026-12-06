"""Per-point features for the learned refinement stage (see learned.py)."""
import numpy as np
from scipy.spatial import cKDTree

FEATURES = ["resid_mrf", "resid_wide", "resid_nbmean", "above_cell2", "above_cell5", "above_cell15",
            "z_minus_nbmean", "nb_std", "normal_z", "planarity", "nb_range", "dist8",
            "frac_ground_mrf", "frac_ground_pmf", "is_pmf", "is_mrf"]

def _terrain(xyz, labels, k, power=2.0):
    tree = cKDTree(xyz[labels, :2]); d, j = tree.query(xyz[:, :2], k=min(k, int(labels.sum())))
    w = 1.0 / (d + 0.5) ** power
    return (xyz[labels, 2][j] * w).sum(1) / w.sum(1)

def _above_cell_min(xyz, cell):
    ix = ((xyz[:, 0] - xyz[:, 0].min()) / cell).astype(int); iy = ((xyz[:, 1] - xyz[:, 1].min()) / cell).astype(int)
    m = np.full((iy.max() + 1, ix.max() + 1), np.inf); np.minimum.at(m, (iy, ix), xyz[:, 2])
    return xyz[:, 2] - m[iy, ix]

def point_features(xyz, g_pmf, g_mrf, nb):
    n = len(xyz); z = xyz[:, 2]
    r_mrf = z - _terrain(xyz, g_mrf, 6)
    r_wide = z - _terrain(xyz, g_mrf, 20)
    pts = xyz[np.c_[np.arange(n), nb]]                        # (n, k+1, 3)
    c = pts - pts.mean(1, keepdims=True)
    cov = np.einsum("nki,nkj->nij", c, c) / pts.shape[1]
    w, v = np.linalg.eigh(cov)                                 # ascending eigenvalues
    normal_z = np.abs(v[:, 2, 0]); planarity = w[:, 0] / np.maximum(w.sum(1), 1e-9)
    nz = pts[:, 1:, 2]
    dist8 = np.linalg.norm(xyz[nb[:, -1], :2] - xyz[:, :2], axis=1)
    X = np.c_[r_mrf, r_wide, r_mrf[nb].mean(1), _above_cell_min(xyz, 2.0), _above_cell_min(xyz, 5.0), _above_cell_min(xyz, 15.0),
              z - nz.mean(1), nz.std(1), normal_z, planarity, nz.max(1) - nz.min(1), dist8,
              g_mrf[nb].mean(1), g_pmf[nb].mean(1), g_pmf, g_mrf]
    return X.astype(np.float32)
