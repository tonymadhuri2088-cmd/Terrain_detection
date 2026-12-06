"""Does re-estimating the terrain over several rounds, or a small neighbour term, improve the MRF step?
Fixed PMF settings (cell 1.0, window 33, pslope 0.15), sigma 0.2; mean over 15 ISPRS samples + the USGS forest tile."""
import glob, itertools, os, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt, read_las
from filters import remove_outliers, pmf, icm_refine
from evaluate import metrics

sets = {os.path.basename(f)[:-4]: read_txt(f) for f in sorted(glob.glob("data/reference/samp*.txt"))}
usgs = read_las("data/usgs/tile_crop.las")
SET = [(r, b) for r in (1, 2, 3) for b in (0.0, 0.1, 0.3)]
res = {k: [] for k in ["PMF"] + SET}; res_u = {}
def run(xyz, ref):
    keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    g, _ = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    def sc(gg): full = np.zeros(len(xyz), bool); full[idx[gg]] = True; return metrics(full, ref)
    out = {"PMF": sc(g)}
    for r, b in SET: out[(r, b)] = sc(icm_refine(xc, g, nb=nb, sigma=0.2, beta=b, rounds=r))
    return out
for k, (xyz, ref) in sets.items():
    for key, m in run(xyz, ref).items(): res[key].append(m)
for key, m in run(*usgs).items(): res_u[key] = m
print("| setting | ISPRS mean F1 | ISPRS mean precision | ISPRS mean recall | USGS tile F1 | USGS precision |\n|---|---|---|---|---|---|")
for key in res:
    ms = res[key]; u = res_u[key]; nm = "plain PMF" if key == "PMF" else f"MRF rounds={key[0]} beta={key[1]}"
    print(f"| {nm} | {np.mean([m['f1'] for m in ms]):.3f} | {np.mean([m['precision'] for m in ms]):.3f} | {np.mean([m['recall'] for m in ms]):.3f} | {u['f1']:.3f} | {u['precision']:.3f} |")
