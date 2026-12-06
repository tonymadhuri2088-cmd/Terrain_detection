"""Synthetic LiDAR scene with known ground truth (used until real LAS data is downloaded)."""
import numpy as np

def true_terrain(x, y):
    """Smooth rolling terrain, so we can measure DTM error exactly."""
    return (4.0 * np.sin(x / 35.0) * np.cos(y / 45.0)
            + 2.5 * np.sin(x / 15.0 + y / 20.0) + 0.03 * x)

def make_scene(size=200, density=2.0, seed=0):
    """Return xyz (N,3), is_ground (N,) bool for a size x size metre scene."""
    rng = np.random.default_rng(seed)
    n = int(size * size * density)
    x, y = rng.uniform(0, size, n), rng.uniform(0, size, n)
    z = true_terrain(x, y) + rng.normal(0, 0.03, n)          # ground + sensor noise
    ground = np.ones(n, bool)

    # buildings: flat-roofed boxes, 8-12 m tall
    for _ in range(12):
        cx, cy = rng.uniform(15, size - 15, 2)
        w, h = rng.uniform(8, 20, 2)
        height = rng.uniform(6, 12)
        m = (abs(x - cx) < w / 2) & (abs(y - cy) < h / 2)
        z[m] = true_terrain(cx, cy) + height + rng.normal(0, 0.03, m.sum())
        ground[m] = False

    # trees: cone-shaped canopies, 5-15 m tall; ~half of canopy hits are ground-level returns
    for _ in range(80):
        cx, cy = rng.uniform(5, size - 5, 2)
        r, height = rng.uniform(2, 4.5), rng.uniform(5, 15)
        d = np.hypot(x - cx, y - cy)
        m = (d < r) & ground & (rng.random(n) < 0.6)
        z[m] = true_terrain(x[m], y[m]) + height * (1 - d[m] / r) + 1.5 + rng.normal(0, 0.1, m.sum())
        ground[m] = False

    # outliers: a few birds / multipath points
    k = int(0.001 * n)
    ox, oy = rng.uniform(0, size, k), rng.uniform(0, size, k)
    oz = np.r_[true_terrain(ox[:k // 2], oy[:k // 2]) + rng.uniform(30, 60, k // 2),
               true_terrain(ox[k // 2:], oy[k // 2:]) - rng.uniform(10, 30, k - k // 2)]
    xyz = np.c_[np.r_[x, ox], np.r_[y, oy], np.r_[z, oz]]
    return xyz, np.r_[ground, np.zeros(k, bool)]
