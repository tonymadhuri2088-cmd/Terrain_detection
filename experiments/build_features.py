import glob, os, sys, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
from features import point_features
os.makedirs("cv/features", exist_ok=True)
for p in sorted(glob.glob("data/reference/samp*.txt")):
    n = os.path.basename(p)[:-4]; xyz, ref = read_txt(p); keep = remove_outliers(xyz); xc = xyz[keep]
    g, _ = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    m = icm_refine(xc, g, nb=nb, sigma=0.2, beta=0.1, rounds=5)
    X = point_features(xc, g, m, nb)
    np.savez_compressed(f"cv/features/{n}.npz", X=X, y=ref[keep], keep=keep, ref_full=ref, mrf=m)
    print(n, X.shape, flush=True)
