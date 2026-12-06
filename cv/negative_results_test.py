import sys, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
from evaluate import metrics
import glob, os
rows=[]
for p in sorted(glob.glob("data/reference/samp*.txt")):
    n=os.path.basename(p)[:-4]; xyz,ref=read_txt(p); keep=remove_outliers(xyz); xc=xyz[keep]; idx=np.where(keep)[0]
    g,_=pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb=nb[:,1:]
    out=[n]
    for kw in (dict(),dict(terrain="median"),dict(bias=-1.0),dict(bias=1.0),dict(bias=2.0)):
        l=icm_refine(xc,g,nb=nb,sigma=0.2,beta=0.1,rounds=5,**kw); full=np.zeros(len(xyz),bool); full[idx[l]]=True
        m=metrics(full,ref); out+= [m["f1"],m["type1"],m["type2"]]
    rows.append(out); print(n," ".join(f"{v:.3f}" for v in out[1:]),flush=True)
a=np.array([r[1:] for r in rows]); print("mean", " ".join(f"{v:.4f}" for v in a.mean(0)))
