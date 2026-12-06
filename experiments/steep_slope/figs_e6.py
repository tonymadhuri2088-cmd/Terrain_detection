import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from experiments.steep_slope import scenes
from experiments.steep_slope.variants import classify_x
R = pd.read_csv("experiments/steep_slope/results/e6_rounds.csv")
def curve(df):
    out = {}
    for (sc, sd), g in df.groupby(["scene", "seed"]): out[(sc, sd)] = g.set_index("r")[["type1", "type2"]].reindex(range(1, 46)).ffill()
    return pd.concat(out, names=["scene", "seed", "r"])
M = curve(R[R.kind == "syn"]); Mi = curve(R[R.kind == "isprs"]); fig, ax = plt.subplots(1, 4, figsize=(23, 5))
for n, c in (("steep_s0.6_t60", "tab:red"), ("steep_s0.45_t60", "tab:orange"), ("G_diag0.6", "tab:purple")): g = M.loc[n].groupby("r").type1.mean(); ax[0].plot(g.index, g.values, c=c, label=n)
ax[0].axvline(5, c="k", ls=":", label="baseline (5 rounds)"); ax[0].set(xlabel="round", ylabel="Type I (%)", title="(a) Steep slopes: extra rounds recover ground"); ax[0].legend(fontsize=8)
g = M.loc["G_bigbld_low"].groupby("r").type2.mean(); ax[1].plot(g.index, g.values, c="tab:blue", label="mean Type II"); stop = R[R.scene == "G_bigbld_low"].groupby("seed").e6_stop.first()
for sd, s in stop.items(): ax[1].scatter(s, M.loc[("G_bigbld_low", sd, s)].type2, c="tab:green", s=22, zorder=3, label="E6 stop (one per seed)" if sd == stop.index[0] else None)
ax[1].axvline(5, c="k", ls=":"); ax[1].set(xlabel="round", ylabel="roof leakage = Type II (%)", title="(b) Low roof on slope: extra rounds leak more"); ax[1].legend(fontsize=8)
g = Mi.groupby("r")[["type1", "type2"]].mean(); ax[2].plot(g.index, g.type1, c="tab:red", label="Type I"); ax[2].plot(g.index, g.type2, c="tab:blue", label="Type II"); ax[2].axvline(5, c="k", ls=":"); ax[2].set(xlabel="round", ylabel="%", title="(c) ISPRS default config, mean of 15 samples"); ax[2].legend()
T = pd.read_csv("experiments/steep_slope/results/e6_isprs_per_sample.csv", index_col=0); x = np.arange(len(T)); ax[3].bar(x - .2, T.E5_dF1, .4, label="E5 (convergence)"); ax[3].bar(x + .2, T.E6_dF1, .4, label="E6"); ax[3].set_xticks(x); ax[3].set_xticklabels(T.index, rotation=70); ax[3].axhline(0, c="k", lw=.5); ax[3].set(ylabel="LOSO F1 change vs baseline (points)", title="(d) ISPRS per sample"); ax[3].legend()
plt.tight_layout(); plt.savefig("experiments/steep_slope/results/fig_e6_rounds.png", dpi=95); plt.close()
rows = [("G_bigbld_low", 202, "low roof on slope, seed 202 (E6 stops by step contact)"), ("G_bigbld_low", 200, "low roof on slope, seed 200 (E6 converges, no step trigger)"), ("steep_s0.6_t60", 200, "steep slope 0.6, 60 m"), ("G_step", 200, "2 m terrace on slope"), ("G_sine", 200, "sinusoidal hillside")]
fig, ax = plt.subplots(5, 3, figsize=(15, 24))
for r, (name, seed, title) in enumerate(rows):
    sc = scenes.get(name, seed); xyz, truth = sc["xyz"], sc["truth"]
    for i, v in enumerate(["B", "E5", "E6"]):
        pred, _ = classify_x(xyz, v); a = ax[r, i]; tp = pred & truth; fn = ~pred & truth; fp = pred & ~truth; tn = ~pred & ~truth
        a.scatter(xyz[tp, 0], xyz[tp, 1], s=1, c="lightgrey"); a.scatter(xyz[tn, 0], xyz[tn, 1], s=1.5, c="tab:green"); a.scatter(xyz[fn, 0], xyz[fn, 1], s=3, c="crimson"); a.scatter(xyz[fp, 0], xyz[fp, 1], s=3, c="blue"); a.set_aspect("equal")
        a.set_title(f"{ {'B':'baseline (5 rounds)','E5':'E5 convergence','E6':'E6 adaptive'}[v]}: {title}\nTypeI {fn.sum()/max(truth.sum(),1)*100:.1f}%  Type II {fp.sum()/max((~truth).sum(),1)*100 if (~truth).any() else 0:.1f}%", fontsize=8.5)
from matplotlib.lines import Line2D
fig.legend([Line2D([], [], marker="o", ls="", c=c) for c in ("lightgrey", "tab:green", "crimson", "blue")], ["ground, correct", "non-ground, correct", "ground missed", "object leaked as ground"], loc="lower center", ncol=4)
plt.savefig("experiments/steep_slope/results/fig_e6_guard_scenes.png", dpi=80, bbox_inches="tight"); plt.close()
b = pd.read_json("experiments/steep_slope/results/bench.jsonl", lines=True); b = b[b.variant.isin(["B", "E5", "E6"])]
print(b.pivot(index="variant", columns="dataset", values="sec_median").to_string()); print(b.pivot(index="variant", columns="dataset", values="peak_rss_MB").to_string())
print(b[b.dataset == "usgs"][["variant", "f1", "type1", "type2"]].to_string(index=False))
