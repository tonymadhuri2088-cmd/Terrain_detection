"""Leave-one-sample-out test of a learned refinement (gradient boosting) on top of the MRF agent."""
import glob, os, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from evaluate import metrics
names = [os.path.basename(p)[:-4] for p in sorted(glob.glob("cv/features/samp*.npz"))]
D = {n: np.load(f"cv/features/{n}.npz") for n in names}
rng = np.random.default_rng(0)
def fit(train, cols, **kw):
    X = np.vstack([D[n]["X"][:, cols] for n in train]); y = np.concatenate([D[n]["y"] for n in train])
    return HistGradientBoostingClassifier(max_depth=4, learning_rate=0.1, max_iter=120, l2_regularization=1.0, random_state=0, **kw).fit(X, y)
def score(n, pred_c):
    d = D[n]; full = np.zeros(len(d["ref_full"]), bool); full[np.where(d["keep"])[0][pred_c]] = True
    return metrics(full, d["ref_full"])
allc = list(range(16)); noagent = [i for i in allc if i not in (0, 1, 2, 12, 13, 14, 15)]
sets = {"MRF agent only": None, "learned (all features)": allc, "learned (shape features only, no MRF/PMF)": noagent}
res = {k: [] for k in sets}
for n in names:
    train = [m for m in names if m != n]
    for k, cols in sets.items():
        pred = D[n]["mrf"] if cols is None else fit(train, cols).predict_proba(D[n]["X"][:, cols])[:, 1] > 0.5
        m = score(n, pred); res[k].append((m["f1"], m["type1"], m["type2"], m["total"]))
    print(n, " ".join(f"{res[k][-1][0]:.3f}" for k in sets), flush=True)
print()
for k, v in res.items():
    a = np.array(v).mean(0); print(f"{k:42s} F1 {a[0]:.4f}  T1 {a[1]*100:.2f}%  T2 {a[2]*100:.2f}%  total {a[3]*100:.2f}%")
base = np.array(res["MRF agent only"])[:, 0]
for k in list(sets)[1:]:
    d = np.array(res[k])[:, 0] - base
    from scipy.stats import wilcoxon
    print(f"{k}: mean diff {d.mean()*100:+.2f} F1 points, wins {int((d>0).sum())}/15, Wilcoxon p={wilcoxon(d).pvalue:.3f}")
