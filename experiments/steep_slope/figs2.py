import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from experiments.steep_slope import scenes
from experiments.steep_slope.variants import classify_x
import protocols as P
V = ["B", "E1b", "E1d", "E2", "E5"]; NM = {"B": "baseline", "E1b": "E1b undamped plane", "E1d": "E1d damped plane", "E2": "E2 padded PMF", "E5": "E5 converge"}
# ---- terrain error (steep 0.6, 60 m, seed 100)
sc = scenes.get("steep_s0.6_t60", 100); xyz, truth = sc["xyz"], sc["truth"]
fig, ax = plt.subplots(3, 5, figsize=(22, 11.5))
for i, v in enumerate(V):
    pred, terr = classify_x(xyz, v); e = terr - sc["tfun"](xyz[:, 0], xyz[:, 1])
    a = ax[0, i]; im = a.scatter(xyz[:, 0], xyz[:, 1], c=np.clip(e, -3, 3), s=2, cmap="RdBu_r", vmin=-3, vmax=3); a.set_title(f"{NM[v]}\nterrain error: bias {np.nanmean(e):+.2f} m, RMSE {np.sqrt(np.nanmean(e**2)):.2f} m", fontsize=10)
    a = ax[1, i]; a.scatter(xyz[pred, 0], xyz[pred, 1], s=2, c="saddlebrown"); a.scatter(xyz[~pred, 0], xyz[~pred, 1], s=3, c="crimson"); a.set_title(f"recall {pred.mean():.3f}  (red = false negative)", fontsize=10)
    a = ax[2, i]; s = np.abs(xyz[:, 1] - 30) < 1.5; o = np.argsort(xyz[s, 0]); a.plot(xyz[s, 0][o], terr[s][o], c="tab:blue", label="estimated"); a.plot(xyz[s, 0][o], sc["tfun"](xyz[s, 0], 0)[o], "k--", lw=1, label="true"); a.set_xlabel("x (uphill ->)"); a.set_ylabel("terrain z"); a.legend(fontsize=8); a.set_title("cross-section (3 m strip)", fontsize=10)
fig.colorbar(im, ax=ax[0, :], shrink=.6, label="estimated - true terrain (m)"); plt.savefig("experiments/steep_slope/results/fig_terrain_error.png", dpi=95, bbox_inches="tight"); plt.close()
# ---- guard scenes
rows = [("G_bigbld_tall", "big building, tall (roof +3 m at uphill edge)"), ("G_bigbld_low", "big building, low (roof +1.5 m at uphill edge)"), ("G_sine", "sinusoidal hillside (max slope 0.6)")]
fig, ax = plt.subplots(3, 5, figsize=(22, 13))
for r, (name, title) in enumerate(rows):
    sc = scenes.get(name, 100); xyz, truth = sc["xyz"], sc["truth"]
    for i, v in enumerate(V):
        pred, _ = classify_x(xyz, v); a = ax[r, i]
        tp = pred & truth; fn = ~pred & truth; fp = pred & ~truth; tn = ~pred & ~truth
        a.scatter(xyz[tp, 0], xyz[tp, 1], s=1, c="lightgrey"); a.scatter(xyz[tn, 0], xyz[tn, 1], s=1.5, c="tab:green"); a.scatter(xyz[fn, 0], xyz[fn, 1], s=3, c="crimson"); a.scatter(xyz[fp, 0], xyz[fp, 1], s=3, c="blue")
        a.set_title(f"{NM[v]}\n{title}\nTypeI {fn.sum()/max(truth.sum(),1)*100:.1f}%  leakage {fp.sum()/max((~truth).sum(),1)*100 if (~truth).any() else 0:.1f}%", fontsize=8.5); a.set_aspect("equal")
from matplotlib.lines import Line2D
fig.legend([Line2D([], [], marker="o", ls="", c=c) for c in ("lightgrey", "tab:green", "crimson", "blue")], ["ground, correct", "non-ground, correct", "ground missed (false negative)", "building leaked as ground (false positive)"], loc="lower center", ncol=4)
plt.savefig("experiments/steep_slope/results/fig_guard_scenes.png", dpi=90, bbox_inches="tight"); plt.close()
# ---- ISPRS per-sample LOSO F1 difference vs baseline
base = P.load("baseline_v1"); VV = ["E1b", "E1c", "E1d", "E2", "E3", "E4", "E5"]; M = {}
b = P.protocol(base, "agent", "LOSO")
for v in VV: a = P.protocol(P.load(f"steep_{v}"), "agent", "LOSO"); M[v] = (a.f1.values - b.f1.values) * 100
M = pd.DataFrame(M, index=b["sample"]); fig, ax = plt.subplots(1, 2, figsize=(16, 5.5))
im = ax[0].imshow(M.T.values, cmap="RdBu", vmin=-4, vmax=4, aspect="auto"); ax[0].set_xticks(range(15)); ax[0].set_xticklabels(M.index, rotation=60); ax[0].set_yticks(range(len(VV))); ax[0].set_yticklabels(VV)
for i in range(len(VV)):
    for j in range(15): ax[0].text(j, i, f"{M.values[j, i]:+.1f}", ha="center", va="center", fontsize=7)
ax[0].set_title("ISPRS per-sample LOSO F1 change vs baseline (points)"); plt.colorbar(im, ax=ax[0])
bn = pd.read_json("experiments/steep_slope/results/bench.jsonl", lines=True); t = bn.pivot(index="variant", columns="dataset", values="sec_median").loc[["B"] + VV]; m = bn.pivot(index="variant", columns="dataset", values="peak_rss_MB").loc[["B"] + VV]
(t.div(t.loc["B"])).plot.bar(ax=ax[1], width=.8); ax[1].set_ylabel("runtime relative to baseline"); ax[1].axhline(1, c="k", lw=.5); ax[1].set_title("Runtime ratio (peak memory ratio in report)"); 
plt.tight_layout(); plt.savefig("experiments/steep_slope/results/fig_isprs_runtime.png", dpi=95); plt.close(); print("figs ok")
