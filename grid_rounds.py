"""Second scoring grid, now including the number of terrain re-estimation rounds.
Usage: python grid_rounds.py cv/grid2_x.csv samp11 samp12 ...   (same CSV columns as grid_scores.py)"""
import csv, itertools, os, sys
import numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
from evaluate import metrics

PMF_GRID = list(itertools.product([1.0], [20.0, 33.0], [0.15, 0.3]))            # cell, max_window, slope
SIGMAS, BETAS, ROUNDS = [0.15, 0.2, 0.3], [0.0, 0.1], [1, 3, 5]
out = sys.argv[1]; names = sys.argv[2:]
new = not os.path.exists(out); f = open(out, "a", newline=""); w = csv.writer(f)
if new: w.writerow(["sample", "method", "params", "precision", "recall", "f1", "type1", "type2", "total"])
for name in names:
    xyz, ref = read_txt(f"data/reference/{name}.txt"); keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    def row(method, params, g):
        full = np.zeros(len(xyz), bool); full[idx[g]] = True; m = metrics(full, ref)
        w.writerow([name, method, params, *(round(float(m[k]), 5) for k in ("precision", "recall", "f1", "type1", "type2", "total"))])
    for cell, win, sl in PMF_GRID:
        g, _ = pmf(xc, cell=cell, max_window=win, slope=sl); p = f"cell={cell};window={win};pslope={sl}"
        row("PMF", p, g)
        for sg, bt, rd in itertools.product(SIGMAS, BETAS, ROUNDS):
            row("PMF+MRF", f"{p};sigma={sg};beta={bt};rounds={rd}", icm_refine(xc, g, nb=nb, sigma=sg, beta=bt, rounds=rd))
    f.flush(); print(name, "done", flush=True)
