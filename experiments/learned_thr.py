import glob, os, numpy as np
from scipy.stats import wilcoxon
from sklearn.ensemble import HistGradientBoostingClassifier
from evaluate import metrics
names=[os.path.basename(p)[:-4] for p in sorted(glob.glob("cv/features/samp*.npz"))]
D={n:np.load(f"cv/features/{n}.npz") for n in names}
P={}
for n in names:
    tr=[m for m in names if m!=n]
    X=np.vstack([D[m]["X"] for m in tr]); y=np.concatenate([D[m]["y"] for m in tr])
    clf=HistGradientBoostingClassifier(max_depth=4,learning_rate=0.1,max_iter=120,l2_regularization=1.0,random_state=0).fit(X,y)
    P[n]=clf.predict_proba(D[n]["X"])[:,1]
def sc(n,pred):
    d=D[n]; full=np.zeros(len(d["ref_full"]),bool); full[np.where(d["keep"])[0][pred]]=True; return metrics(full,d["ref_full"])
base=np.array([sc(n,D[n]["mrf"])["f1"] for n in names])
print("thr   F1     T1     T2   total  mean diff  wins  p")
for thr in (0.5,0.6,0.7,0.8,0.9):
    r=np.array([[sc(n,P[n]>thr)[k] for k in ("f1","type1","type2","total")] for n in names]); d=r[:,0]-base
    print(f"{thr:.1f} {r[:,0].mean():.4f} {r[:,1].mean()*100:5.2f}% {r[:,2].mean()*100:5.2f}% {r[:,3].mean()*100:5.2f}%  {d.mean()*100:+.2f}  {int((d>0).sum())}/15  {wilcoxon(d).pvalue:.3f}")
# average the agent's own decision and the learned probability
for a in (0.5,):
    r=np.array([[sc(n,(0.5*P[n]+0.5*D[n]["mrf"])>0.5)[k] for k in ("f1","type1","type2","total")] for n in names]); d=r[:,0]-base
    print("blend(AND-ish) ",f"{r[:,0].mean():.4f}",f"{d.mean()*100:+.2f}",f"{int((d>0).sum())}/15")
print("per-sample diff at 0.7:", " ".join(f"{n[4:]}:{(np.array([sc(n,P[n]>0.7)['f1']])-base[names.index(n)])[0]*100:+.1f}" for n in names))
