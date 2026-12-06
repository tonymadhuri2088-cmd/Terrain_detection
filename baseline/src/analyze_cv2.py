"""Leave-one-sample-out validation including the number of re-estimation rounds (cv/grid2_all.csv)."""
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
df = pd.read_csv("cv/grid2_all.csv"); samples = sorted(df["sample"].unique()); n = len(samples)
mrf = df[df.method == "PMF+MRF"].copy()
p = mrf.params.str.extract(r"(cell=[\d.]+;window=[\d.]+;pslope=[\d.]+);sigma=([\d.]+);beta=([\d.]+);rounds=(\d+)")
mrf["pmf"], mrf["sigma"], mrf["beta"], mrf["rounds"] = p[0], p[1].astype(float), p[2].astype(float), p[3].astype(int)

def loo(d):
    f1 = d.pivot(index="sample", columns="params", values="f1"); rows, chosen = [], []
    for s in samples:
        best = f1.drop(index=s).mean().idxmax(); chosen.append(best)
        rows.append(d[(d["sample"] == s) & (d.params == best)].iloc[0])
    return pd.DataFrame(rows).set_index("sample"), chosen

pm, c_pm = loo(df[df.method == "PMF"])
m_all, c_all = loo(mrf)                         # all 72 MRF settings, incl. rounds
m_r1, c_r1 = loo(mrf[mrf.rounds == 1])          # only 1 round (the earlier version)
out = [f"# Leave-one-sample-out validation with re-estimation rounds ({n} ISPRS samples)\n",
       "Settings are chosen on the other 14 samples, then scored on the held-out one.\n",
       "| Method | Held-out mean F1 | Type I | Type II | Total error | beats plain PMF on |\n|---|---|---|---|---|---|"]
for nm, h in (("Plain PMF (best of 4 settings)", pm), ("MRF, 1 round (earlier version)", m_r1), ("MRF, 1/3/5 rounds (new)", m_all)):
    wins = "-" if nm.startswith("Plain") else f"{int((h.f1 > pm.f1).sum())} of {n}"
    out.append(f"| {nm} | **{h.f1.mean():.3f}** | {h.type1.mean()*100:.1f}% | {h.type2.mean()*100:.1f}% | {h.total.mean()*100:.1f}% | {wins} |")
d = (m_all.f1 - pm.f1)
try: pv = wilcoxon(m_all.f1, pm.f1).pvalue
except Exception: pv = float("nan")
out.append(f"\nNew MRF minus plain PMF, held-out: mean {100*d.mean():+.2f} F1 points (min {100*d.min():+.1f}, max {100*d.max():+.1f}); Wilcoxon signed-rank p = {pv:.3f} (15 samples, treat as a rough guide).")
d1 = (m_all.f1 - m_r1.f1)
out.append(f"New MRF (rounds allowed) minus 1-round MRF: mean {100*d1.mean():+.2f} points.\n")
out.append("Best / worst held-out gains over plain PMF: " + ", ".join(f"{s} ({100*g:+.1f})" for s, g in d.sort_values().iloc[[-1, -2, -3]].items()) + " / " + ", ".join(f"{s} ({100*g:+.1f})" for s, g in d.sort_values().iloc[[0, 1, 2]].items()) + "\n")
out.append("Settings chosen per fold (MRF new): " + "; ".join(f"`{k}` x{v}" for k, v in pd.Series(c_all).value_counts().head(4).items()) + "\n")
out.append("## Effect of each setting (mean F1 over all 15 samples, averaging over the other settings)\n")
for col in ("rounds", "sigma", "beta"):
    t = mrf.groupby(col).f1.mean(); out.append(f"- {col}: " + ", ".join(f"{k:g} → {v:.3f}" for k, v in t.items()))
pb = df[df.method == "PMF"].f1.mean(); out.append(f"- plain PMF (average of its 4 settings): {pb:.3f}")
open("cv/cv_summary2.md", "w").write("\n".join(out)); print("\n".join(out))
