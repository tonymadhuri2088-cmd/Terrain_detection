"""Score every setting on every sample and append rows to a CSV (run in chunks: python grid_scores.py out.csv samp11 samp12 ...).
Rows: sample, method, params, precision, recall, f1, type1, type2, total. Every labelled point is scored
(points dropped as outliers count as predicted non-ground)."""
import csv, itertools, os, sys
import numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, slope_filter, icm_refine
from evaluate import metrics

PMF_GRID = list(itertools.product([1.0, 1.5], [20.0, 33.0], [0.15, 0.3]))          # cell, max_window, slope
SIGMAS, BETAS = [0.2, 0.3, 0.5], [0.0, 0.3, 0.6, 1.0]                                # MRF settings (beta=0: no neighbour term)
SLOPE_LIMITS = [0.35, 0.7, 1.0]

out = sys.argv[1]; names = sys.argv[2:]
new = not os.path.exists(out)
f = open(out, "a", newline=""); w = csv.writer(f)
if new: w.writerow(["sample", "method", "params", "precision", "recall", "f1", "type1", "type2", "total"])

for name in names:
    xyz, ref = read_txt(f"data/reference/{name}.txt"); keep = remove_outliers(xyz); xyz_c = xyz[keep]
    _, nb = cKDTree(xyz_c[:, :2]).query(xyz_c[:, :2], k=9); nb = nb[:, 1:]
    idx = np.where(keep)[0]
    def row(method, params, g):
        full = np.zeros(len(xyz), bool); full[idx[g]] = True; m = metrics(full, ref)
        w.writerow([name, method, params, *(round(float(m[k]), 5) for k in ("precision", "recall", "f1", "type1", "type2", "total"))])
    for cell, win, sl in PMF_GRID:
        g, terr = pmf(xyz_c, cell=cell, max_window=win, slope=sl)
        p = f"cell={cell};window={win};pslope={sl}"
        row("PMF", p, g)
        for sg, bt in itertools.product(SIGMAS, BETAS):
            row("PMF+MRF", f"{p};sigma={sg};beta={bt}", icm_refine(xyz_c, g, nb=nb, sigma=sg, beta=bt))
    for ms in SLOPE_LIMITS:
        row("Slope", f"max_slope={ms}", slope_filter(xyz_c, max_slope=ms))
    f.flush(); print(name, "done", flush=True)
