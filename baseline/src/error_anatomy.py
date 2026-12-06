import glob, os, numpy as np
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf, icm_refine
bins=[0,0.2,0.5,1,2,5,1e9]; tot=np.zeros(len(bins)-1); t1=np.zeros(len(bins)-1)
for p in sorted(glob.glob("data/reference/samp*.txt")):
    xyz,ref=read_txt(p); keep=remove_outliers(xyz); xc=xyz[keep]; rc=ref[keep]
    g,_=pmf(xc,cell=1.0,max_window=33.0,slope=0.15)
    _,nb=cKDTree(xc[:,:2]).query(xc[:,:2],k=9); nb=nb[:,1:]
    l=icm_refine(xc,g,nb=nb,sigma=0.2,beta=0.1,rounds=5)
    T=cKDTree(xc[rc,:2]); d,j=T.query(xc[:,:2],k=4); w=1/(d+0.3)**2; tz=(xc[rc,2][j]*w).sum(1)/w.sum(1)
    h=xc[:,2]-tz
    fp=l&~rc; fn=~l&rc
    tot+=np.histogram(h[fp],bins)[0]
    t1+=np.histogram(np.abs(h[fn]),bins)[0]
print("height above true ground (m) bins",bins)
print("kept objects (Type II) share:",np.round(tot/tot.sum(),3), int(tot.sum()))
print("removed ground (Type I), |dz| share:",np.round(t1/t1.sum(),3), int(t1.sum()))
