"""Extra summary figures fig09-fig12 from the stored tables (no re-classification).  PYTHONPATH=. python final/make_figures_extra.py
fig09 method comparison, fig10 paired per-sample change, fig11 ablation, fig12 runtime and memory scaling. Same conventions as make_figures.py: F1 and error rates in %, PMF grey, agent blue."""
import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 10.5, "axes.titlesize": 11.5, "axes.labelsize": 10.5, "legend.fontsize": 9.5, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100, "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.6})
C = dict(slope="#c9b99a", PMF="#8c8c8c", agent="#1f6fb4", good="#2a9d5c", bad="#d62728"); D = "docs/figures/"
def save(fig, name): fig.savefig(D + name + ".png", dpi=170, bbox_inches="tight"); fig.savefig(D + name + ".pdf", bbox_inches="tight"); plt.close(fig); print("wrote", name)
S = pd.read_csv("docs/tables/per_sample_loso_baseline.csv"); P = json.load(open("docs/tables/baseline_vs_pmf_paired.json"))

def fig9():
    # held-out means: slope from cv/cv_summary.md, PMF and agent recomputed from the per-sample LOSO table
    m = {"Slope filter\n(Vosselman 2000)": (90.4, 7.6, 23.4, 11.5), "PMF, tuned\n(Zhang 2003)": (S.PMF_F1.mean(), S.PMF_TypeI.mean(), S.PMF_TypeII.mean(), 6.5), "Proposed agent\n(PMF + 5 rounds)": (S.agent_F1.mean(), S.agent_TypeI.mean(), S.agent_TypeII.mean(), 4.9)}
    cols = [C["slope"], C["PMF"], C["agent"]]; fig, ax = plt.subplots(1, 4, figsize=(13, 3.9))
    for j, (t, lo) in enumerate((("F1 (%)", False), ("Type I error (%)", True), ("Type II error (%)", True), ("Total error (%)", True))):
        v = [x[j] for x in m.values()]; b = ax[j].bar(range(3), v, color=cols, width=0.7, edgecolor="white")
        for i, y in enumerate(v): ax[j].text(i, y, f"{y:.1f}", ha="center", va="bottom", fontweight="bold", fontsize=10.5)
        ax[j].set_xticks(range(3)); ax[j].set_xticklabels(["Slope", "PMF", "Agent"]); ax[j].set_title(t + ("  (lower is better)" if lo else "  (higher is better)"), fontsize=10.5)
        ax[j].set_ylim(80 if j == 0 else 0, (100 if j == 0 else max(v) * 1.2)); ax[j].grid(axis="x", visible=False)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in cols], [k.replace("\n", " ") for k in m], loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.07)); fig.suptitle("Fig. 9  Held-out comparison on the 15 ISPRS samples (leave-one-sample-out)", fontsize=12, fontweight="bold", y=1.03); fig.tight_layout(); save(fig, "fig09_method_comparison")

def fig10():
    T = S.sort_values("dF1").reset_index(drop=True); y = np.arange(len(T)); fig, ax = plt.subplots(1, 2, figsize=(12.5, 5.6), gridspec_kw=dict(width_ratios=[1.6, 1]))
    for i, r in T.iterrows(): ax[0].plot([r.PMF_F1, r.agent_F1], [i, i], c=C["good"] if r.dF1 > 0 else C["bad"], lw=2.2, alpha=0.8, zorder=1)
    ax[0].scatter(T.PMF_F1, y, c=C["PMF"], s=55, zorder=2, label="PMF"); ax[0].scatter(T.agent_F1, y, c=C["agent"], s=55, zorder=3, label="Proposed agent")
    ax[0].set_yticks(y); ax[0].set_yticklabels(T["sample"]); ax[0].set_xlabel("held-out F1 (%)"); ax[0].set_title("Per-sample F1: PMF to agent (green = gain, red = loss)"); ax[0].legend(loc="lower left"); ax[0].grid(axis="y", visible=False)
    cl = [C["good"] if d > 0 else C["bad"] for d in T.dF1]; ax[1].barh(y, T.dF1, color=cl, height=0.7); ax[1].axvline(0, c="k", lw=0.8)
    ax[1].axvline(P["mean_diff"], c=C["agent"], lw=2, ls="--"); ax[1].axvspan(P["ci_lo"], P["ci_hi"], color=C["agent"], alpha=0.13)
    ax[1].text(P["mean_diff"] + 0.15, 0.4, f"mean +{P['mean_diff']:.2f}\n95% CI [{P['ci_lo']:+.2f}, {P['ci_hi']:+.2f}]\n{int(P['wins'])} wins / {int(P['losses'])} losses\nWilcoxon p = {P['p']:.3f}", fontsize=9.5, color=C["agent"], va="bottom")
    ax[1].set_yticks(y); ax[1].set_yticklabels([]); ax[1].set_xlabel("change in F1, agent minus PMF (points)"); ax[1].set_title("Paired difference with bootstrap CI"); ax[1].grid(axis="y", visible=False)
    fig.suptitle("Fig. 10  Where the agent helps and where it does not", fontsize=12.5, fontweight="bold"); fig.tight_layout(); save(fig, "fig10_paired_per_sample")

def fig11():
    A = pd.read_csv("docs/tables/ablation_marginals.csv", index_col=0).iloc[:, 0]; groups = [("Rounds", ["rounds = 1", "rounds = 3", "rounds = 5"], ["1", "3", "5"]), ("Likelihood sigma (m)", ["sigma = 0.15", "sigma = 0.2", "sigma = 0.3"], ["0.15", "0.2", "0.3"]), ("Neighbour weight beta", ["beta = 0.0", "beta = 0.1"], ["0", "0.1"])]
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.9), sharey=True); base = A["plain PMF (mean of 4 settings)"]
    for a, (t, keys, lab) in zip(ax, groups):
        v = [A[k] for k in keys]; b = a.bar(range(len(v)), v, color=C["agent"], width=0.6)
        for i, y in enumerate(v): a.text(i, y + 0.03, f"{y:.2f}", ha="center", fontweight="bold")
        a.axhline(base, c=C["PMF"], ls="--", lw=1.6); a.set_xticks(range(len(v))); a.set_xticklabels(lab); a.set_xlabel(t); a.grid(axis="x", visible=False)
    ax[2].text(1.45, base + 0.04, f"plain PMF {base:.2f}", color="#555", fontsize=9.5, ha="right"); ax[0].set_ylabel("mean F1 over 15 samples (%)"); ax[0].set_ylim(94, 96)
    fig.suptitle("Fig. 11  Ablation: the gain comes from re-estimating the terrain; the neighbour term adds nothing", fontsize=12, fontweight="bold", y=1.03); fig.tight_layout(); save(fig, "fig11_ablation")

def fig12():
    R = [json.loads(l) for f in ("runs/bench_baseline.jsonl", "final/verification/bench_final.jsonl") for l in open(f)]; R = pd.DataFrame(R)
    old = R.iloc[:5]; now = R.iloc[5:]; fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.2))
    ax[0].plot(old.n_points / 1e3, old.total_agent, "o-", c=C["agent"], label="archived baseline run"); ax[0].plot(now.n_points / 1e3, now.total_agent, "s--", c=C["good"], label="final verification run")
    for _, r in pd.concat([now, old.iloc[[-1]]]).iterrows(): ax[0].annotate(r.dataset, (r.n_points / 1e3, r.total_agent), textcoords="offset points", xytext=(7, -14) if r.dataset != "synth500" else (-4, -16), fontsize=8.5, ha="left" if r.dataset != "synth500" else "right")
    ax[0].set_xlabel("points (thousands)"); ax[0].set_ylabel("total run time (s)"); ax[0].set_title("Run time vs size (two sessions differ by up to 2x)"); ax[0].legend()
    pk = R.groupby("dataset", sort=False).agg(n=("n_points", "first"), mb=("dtm_peakMB", "max")).sort_values("n"); ax[1].bar(range(len(pk)), pk.mb, color=C["PMF"]); ax[1].set_xticks(range(len(pk))); ax[1].set_xticklabels(pk.index, rotation=30, ha="right")
    for i, v in enumerate(pk.mb): ax[1].text(i, v, f"{v:.0f}", ha="center", va="bottom", fontsize=9)
    ax[1].set_ylabel("peak memory (MB)"); ax[1].set_title("Peak memory stays below 0.5 GB"); ax[1].grid(axis="x", visible=False)
    fig.suptitle("Fig. 12  Cost on a 4-core CPU", fontsize=12.5, fontweight="bold"); fig.tight_layout(); save(fig, "fig12_runtime_memory")
if __name__ == "__main__": fig9(); fig10(); fig11(); fig12()
