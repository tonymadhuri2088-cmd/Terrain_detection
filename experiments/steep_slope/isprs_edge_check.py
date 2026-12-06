"""Does the edge-band effect show up on the 15 ISPRS samples? Default pipeline (not tuned). Ground FN rate within 16 m of the cloud's bounding-box edge vs interior."""
import numpy as np, json
from lasio import read_txt
from pipeline import classify, Config
from evalkit import NAMES
rows = []
for n in NAMES:
    xyz, ref = read_txt(f"data/reference/{n}.txt"); g, _ = classify(xyz, Config())
    lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0); d = np.minimum((xyz[:, :2] - lo), (hi - xyz[:, :2])).min(1); e = d < 16
    gt = ref; fn_e = (gt & ~g & e).sum() / max((gt & e).sum(), 1); fn_i = (gt & ~g & ~e).sum() / max((gt & ~e).sum(), 1)
    rows.append((n, float(e.mean()), float(fn_e), float(fn_i), int((gt & ~g).sum()), int((gt & ~g & e).sum())))
    print(f"{n}: edge share of points {e.mean():.2f}  ground-FN rate edge {fn_e:.3f} vs interior {fn_i:.3f}   FN total {rows[-1][4]}, in edge band {rows[-1][5]}")
a = np.array([r[1:] for r in rows]); print(f"MEAN edge FN rate {a[:,1].mean():.3f}  interior {a[:,2].mean():.3f}  | share of all ground FNs lying in the 16 m band {a[:,4].sum()/a[:,3].sum():.2f} vs edge share of points {a[:,0].mean():.2f}")
