import glob, os, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
from evaluate import metrics
rows = []
for f in sorted(glob.glob("data/reference/samp*.txt")):
    xyz, ref = read_txt(f); keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    g, _ = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    def sc(gg): full = np.zeros(len(xyz), bool); full[idx[gg]] = True; return metrics(full, ref)
    rows.append((os.path.basename(f)[:-4], sc(g)["f1"], sc(icm_refine(xc, g, nb=nb, sigma=0.2, beta=0.1, rounds=1))["f1"], sc(icm_refine(xc, g, nb=nb, sigma=0.2, beta=0.1, rounds=3))["f1"]))
a = np.array([r[1:] for r in rows])
print("sample  PMF   MRF(r=1)  MRF(r=3)")
for r in rows: print(f"{r[0]}  {r[1]:.3f}  {r[2]:.3f}     {r[3]:.3f}")
print("mean   ", " ".join(f"{v:.3f}" for v in a.mean(0)))
print(f"r=3 beats plain PMF on {(a[:,2]>a[:,0]).sum()}/15, beats r=1 on {(a[:,2]>a[:,1]).sum()}/15; r=1 beats plain PMF on {(a[:,1]>a[:,0]).sum()}/15")
