"""The production ground-classification pipeline: validate -> outliers -> PMF -> agent (MRF/ICM).
Output labels are defined for every INPUT point (False for rejected points)."""
import time, logging
from dataclasses import dataclass, asdict, field
import numpy as np
from scipy.spatial import cKDTree
from filters import remove_outliers, pmf
from agent import refine
from lasio import InputError

log = logging.getLogger("lidar_dtm")


@dataclass
class Config:
    cell: float = 1.0            # PMF / DTM grid size (m)
    max_window: float = 33.0     # PMF largest window (m); must exceed the biggest building
    pmf_slope: float = 0.15      # PMF terrain slope allowance
    sigma: float = 0.2           # agent: spread (m) of ground around the estimated terrain
    beta: float = 0.1            # agent: neighbour-agreement strength (0 = off; ablation shows no benefit)
    rounds: int = 5              # agent: terrain re-estimation rounds
    neighbours: int = 8          # agent: neighbours in the MRF
    min_points: int = 50         # refuse to run on fewer valid points
    workers: int = -1            # CPU threads for KD-tree queries (-1 = all); results do not depend on it
    # optional variants of the agent, all OFF; tested and rejected as defaults (runs/DECISIONS.md)
    self_exclude: bool = False
    adapt_gain: float = 0.0
    below_pen: float = 6.0

    def validate(self):
        for name, lo in (("cell", 0), ("max_window", 0), ("sigma", 0)):
            if not getattr(self, name) > lo: raise InputError(f"config: {name} must be > {lo}")
        if self.rounds < 0 or self.beta < 0 or self.neighbours < 1: raise InputError("config: rounds, beta must be >= 0 and neighbours >= 1")
        if self.min_points < 10: raise InputError("config: min_points must be at least 10")
        return self


def validate_points(xyz, min_points):
    """Returns (finite_mask, report). Raises InputError for unusable input."""
    xyz = np.asarray(xyz)
    if xyz.ndim != 2 or xyz.shape[1] < 3:
        raise InputError(f"point array must have shape (N, 3+), got {xyz.shape}")
    if len(xyz) == 0:
        raise InputError("the point cloud is empty")
    finite = np.isfinite(xyz[:, :3]).all(1)
    n_bad = int((~finite).sum())
    if n_bad: log.warning("dropping %d points with NaN/inf coordinates", n_bad)
    if finite.sum() < min_points:
        raise InputError(f"only {int(finite.sum())} valid points (minimum {min_points})")
    p = xyz[finite, :3]
    if np.ptp(p[:, 0]) == 0 and np.ptp(p[:, 1]) == 0:
        raise InputError("all points share the same X/Y location")
    return finite, dict(n_input=int(len(xyz)), n_nonfinite=n_bad)


def classify(xyz, cfg=None):
    """Returns (is_ground over all input points, info dict with counts and stage timings)."""
    cfg = (cfg or Config()).validate()
    finite, rep = validate_points(xyz, cfg.min_points)
    pts = np.asarray(xyz, float)[finite, :3]
    t = {}; t0 = time.perf_counter()
    keep = remove_outliers(pts, workers=cfg.workers); t["outliers"] = time.perf_counter() - t0
    xc = pts[keep]
    if len(xc) < cfg.min_points: raise InputError(f"only {len(xc)} points left after outlier removal (minimum {cfg.min_points})")
    log.info("%d points, %d outliers removed", len(pts), int((~keep).sum()))
    t0 = time.perf_counter(); g0, _ = pmf(xc, cell=cfg.cell, max_window=cfg.max_window, slope=cfg.pmf_slope); t["pmf"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    k = min(cfg.neighbours, len(xc) - 1)
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=k + 1, workers=cfg.workers); nb = nb[:, 1:]
    g = refine(xc, g0, nb, sigma=cfg.sigma, beta=cfg.beta, rounds=cfg.rounds, self_exclude=cfg.self_exclude,
               adapt_gain=cfg.adapt_gain, below_pen=cfg.below_pen, workers=cfg.workers)
    t["agent"] = time.perf_counter() - t0
    if g.sum() == 0:
        raise InputError("no ground points found; check the units/extent of the input and the PMF window")
    out = np.zeros(len(xyz), bool); idx = np.where(finite)[0][np.where(keep)[0]]; out[idx[g]] = True
    info = dict(**rep, n_outliers=int((~keep).sum()), n_ground=int(g.sum()), n_ground_pmf=int(g0.sum()), seconds={k_: round(v, 3) for k_, v in t.items()}, config=asdict(cfg))
    log.info("ground: %d of %d points (PMF alone: %d)", info["n_ground"], len(xc), info["n_ground_pmf"])
    return out, info
