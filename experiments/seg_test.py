import sys, glob, os, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
from segments import remove_plateaus
from evaluate import metrics
configs = {"none": None, "f.8 s1.5": dict(step=1.5), "f.8 s1.0": dict(step=1.0), "f.9 s1.0": dict(step=1.0, frac=0.9), "f.7 s1.0": dict(step=1.0, frac=0.7), "f.8 s1.5 a10k": dict(step=1.5, max_area=10000.0)}
res = {k: [] for k in configs}
for p in sorted(glob.glob("data/reference/samp*.txt")):
    n = os.path.basename(p)[:-4]; xyz, ref = read_txt(p); keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    g, _ = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    l = icm_refine(xc, g, nb=nb, sigma=0.2, beta=0.1, rounds=5)
    line = [n]
    for k, kw in configs.items():
        lab = l if kw is None else remove_plateaus(xc, l, **kw)
        full = np.zeros(len(xyz), bool); full[idx[lab]] = True; m = metrics(full, ref)
        res[k].append((m["f1"], m["type1"], m["type2"], m["total"])); line.append(f"{m['f1']:.3f}")
    print(*line, flush=True)
for k, v in res.items():
    a = np.array(v).mean(0); print(f"{k:16s} F1 {a[0]:.4f}  T1 {a[1]*100:.2f}%  T2 {a[2]*100:.2f}%  tot {a[3]*100:.2f}%")
