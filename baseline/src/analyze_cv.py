"""Fair evaluation from cv/grid_all.csv.
1. Leave-one-sample-out: for each sample, pick the setting with best mean F1 on the OTHER 14 samples, score it on the held-out one.
2. Ablation of the MRF (sigma, beta; beta = 0 means no neighbour smoothing) next to plain PMF.
3. ISPRS error rates (type I, type II, total) on held-out samples."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt

df = pd.read_csv("cv/grid_all.csv"); samples = sorted(df["sample"].unique()); n = len(samples)
out = []

# ---------- 1. leave-one-sample-out ----------
loo, chosen = [], {}
for meth in ("PMF", "Slope", "PMF+MRF"):
    d = df[df.method == meth]; f1 = d.pivot(index="sample", columns="params", values="f1")
    for s in samples:
        best = f1.drop(index=s).mean().idxmax()
        r = d[(d["sample"] == s) & (d.params == best)].iloc[0]
        loo.append(dict(sample=s, method=meth, params=best, **{k: r[k] for k in ("precision", "recall", "f1", "type1", "type2", "total")}))
        chosen.setdefault(meth, []).append(best)
loo = pd.DataFrame(loo)
DEFAULTS = {"PMF": "cell=1.5;window=33.0;pslope=0.15", "PMF+MRF": "cell=1.5;window=33.0;pslope=0.15;sigma=0.3;beta=0.6", "Slope": "max_slope=0.35"}
dflt = pd.concat([df[(df.method == m) & (df.params == p)] for m, p in DEFAULTS.items()])
allbest = {m: df[df.method == m].groupby("params").f1.mean().max() for m in DEFAULTS}

out.append(f"# Fair evaluation on {n} ISPRS samples\n")
out.append("## 1. Mean F1 (and ISPRS error rates) under three protocols\n")
rows = []
for m in ("PMF", "Slope", "PMF+MRF"):
    h = loo[loo.method == m]; d = dflt[dflt.method == m]
    rows.append(f"| {m} | {d.f1.mean():.3f} | {allbest[m]:.3f} | **{h.f1.mean():.3f}** | {h.type1.mean()*100:.1f}% | {h.type2.mean()*100:.1f}% | {h.total.mean()*100:.1f}% |")
out.append("| Method | Fixed default settings | Best settings tuned on ALL 15 (optimistic) | **Held-out (leave-one-out)** | Type I error | Type II error | Total error |\n|---|---|---|---|---|---|---|\n" + "\n".join(rows))
out.append("\nHeld-out = each sample is scored with settings chosen WITHOUT looking at it, so it is the honest number. Error rates are the held-out averages. "
           "Type I = ground points wrongly removed; Type II = object points wrongly kept as ground; total = all wrong points / all points.\n")

# paired comparison on held-out samples
a = loo[loo.method == "PMF+MRF"].set_index("sample").f1; b = loo[loo.method == "PMF"].set_index("sample").f1; c = loo[loo.method == "Slope"].set_index("sample").f1
out.append("## 2. Does the MRF step help? (held-out, per sample)\n")
out.append(f"- PMF+MRF beats plain PMF on **{int((a > b).sum())} of {n}** samples; mean gain {100*(a-b).mean():+.2f} F1 points (range {100*(a-b).min():+.1f} to {100*(a-b).max():+.1f}).")
out.append(f"- PMF+MRF beats the slope filter on {int((a > c).sum())} of {n} samples; mean gain {100*(a-c).mean():+.2f} points.")
gain = (a - b).sort_values(ascending=False)
out.append("- Biggest MRF gains: " + ", ".join(f"{s} ({100*g:+.1f})" for s, g in gain.head(3).items()) + ". Biggest losses: " + ", ".join(f"{s} ({100*g:+.1f})" for s, g in gain.tail(3).items()) + ".\n")
out.append("Settings picked in each fold (how stable the learned settings are):\n")
for m in ("PMF", "PMF+MRF", "Slope"):
    vc = pd.Series(chosen[m]).value_counts()
    out.append(f"- {m}: " + "; ".join(f"`{k}` x{v}" for k, v in vc.head(3).items()))

# ---------- 3. ablation ----------
mrf = df[df.method == "PMF+MRF"].copy()
parts = mrf.params.str.extract(r"(cell=[\d.]+;window=[\d.]+;pslope=[\d.]+);sigma=([\d.]+);beta=([\d.]+)"); mrf["pmf"] = parts[0]; mrf["sigma"] = parts[1].astype(float); mrf["beta"] = parts[2].astype(float)
best_pmf = mrf.groupby("pmf").f1.mean().idxmax(); m2 = mrf[mrf.pmf == best_pmf]
base = df[(df.method == "PMF") & (df.params == best_pmf)].f1.mean()
tab = m2.groupby(["sigma", "beta"]).f1.mean().unstack()
out.append(f"\n## 3. Ablation of the MRF (PMF part fixed at `{best_pmf}`, mean F1 over all 15 samples)\n")
out.append(f"Plain PMF with the same PMF settings and no MRF: **{base:.3f}**\n")
out.append("| sigma \\ beta (neighbour strength) | " + " | ".join(f"{b:g}" for b in tab.columns) + " |\n|---|" + "---|" * len(tab.columns))
for sg, r in tab.iterrows(): out.append(f"| {sg:g} | " + " | ".join(f"{v:.3f}" for v in r) + " |")
out.append("\n- beta = 0: each point is judged alone against the estimated terrain (probabilistic height test, no neighbours).")
out.append("- beta > 0: neighbours vote (the Markov Random Field part). Compare the beta = 0 column with the others to see what the neighbour term itself adds.")
bz = tab[0.0].max(); bb = tab.drop(columns=0.0).values.max()
out.append(f"- Best without neighbours: {bz:.3f}; best with neighbours: {bb:.3f}; plain PMF: {base:.3f}.\n")

fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
for sg in tab.index: ax[0].plot(tab.columns, tab.loc[sg], marker="o", label=f"sigma={sg:g}")
ax[0].axhline(base, color="gray", ls="--", label="plain PMF"); ax[0].set_xlabel("beta (neighbour strength, 0 = no neighbours)"); ax[0].set_ylabel("mean F1 (15 samples)"); ax[0].set_title("MRF ablation"); ax[0].legend()
x = np.arange(n); wd = 0.27
for i, (nm, s_, col) in enumerate((("PMF", b, "#7f8c8d"), ("Slope", c, "#c0392b"), ("PMF+MRF", a, "#27ae60"))): ax[1].bar(x + (i - 1) * wd, s_.values, wd, label=nm, color=col)
ax[1].set_xticks(x); ax[1].set_xticklabels(samples, rotation=60); ax[1].set_ylim(0.6, 1.0); ax[1].set_ylabel("held-out F1"); ax[1].set_title("Held-out F1 per sample (leave-one-out)"); ax[1].legend(ncol=3)
plt.tight_layout(); plt.savefig("cv/ablation.png", dpi=110)
open("cv/cv_summary.md", "w").write("\n".join(out)); print("\n".join(out))
