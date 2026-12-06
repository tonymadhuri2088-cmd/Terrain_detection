import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from experiments.steep_slope.diag import plane, setup, trace, cutoffs
S = 0.6; xyz, tz = plane(8000, S, 0); keep, xc, g0, nb = setup(xyz); R = trace(xc, g0, nb, rounds=5); fin = R[4]["labels"]; tt = tz(xc[:, 0], xc[:, 1])
d2 = json.load(open("experiments/steep_slope/diag2.json")); d3 = json.load(open("experiments/steep_slope/diag3.json")); lo, hi = cutoffs()
fig, ax = plt.subplots(2, 3, figsize=(18, 10.5))
a = ax[0, 0]; strip = np.abs(xc[:, 1] - 30) < 1.5; o = np.argsort(xc[strip, 0]); xs = xc[strip, 0][o]
a.scatter(xc[strip, 0][fin[strip]], xc[strip, 2][fin[strip]], s=6, c="saddlebrown", label="classified ground (TP)"); a.scatter(xc[strip, 0][~fin[strip]], xc[strip, 2][~fin[strip]], s=10, c="crimson", label="false negative")
a.plot(xs, S * xs, "k--", lw=1, label="true terrain"); a.plot(xs, R[0]["terr"][strip][o], c="tab:blue", lw=1.5, label="estimated terrain, round 1 (labels = PMF)"); a.plot(xs, R[4]["terr"][strip][o], c="tab:green", lw=1.5, label="estimated terrain, round 5")
a.set(xlabel="x (m, uphill ->)", ylabel="z (m)", title="(a) Cross-section (3 m strip): terrain estimate lags below the true slope"); a.legend(fontsize=8)
a = ax[0, 1]; a.scatter(xc[fin, 0], xc[fin, 1], s=2, c="saddlebrown", label="ground"); a.scatter(xc[~fin, 0], xc[~fin, 1], s=3, c="green", label="non-ground"); a.set(title="(b) Final classification (all points are truly ground)", xlabel="x (uphill ->)", ylabel="y"); a.legend(markerscale=5, loc="lower left")
a = ax[0, 2]; im = a.scatter(xc[:, 0], xc[:, 1], s=2, c="lightgrey"); a.scatter(xc[~g0, 0], xc[~g0, 1], s=2, c="orange", label="PMF false negatives"); a.scatter(xc[~fin, 0], xc[~fin, 1], s=4, c="crimson", label="still false negative after 5 rounds"); a.legend(markerscale=4, loc="lower left"); a.set(title="(c) False negatives: PMF vs agent (uphill edge band persists)", xlabel="x", ylabel="y")
a = ax[1, 0]; r = R[4]["resid"]; bins = np.linspace(-1, 12, 131); a.hist(r[fin], bins, color="saddlebrown", alpha=.8, label=f"TP (n={fin.sum()})"); a.hist(r[~fin], bins, color="crimson", alpha=.8, label=f"FN (n={(~fin).sum()})"); a.set_yscale("log"); a.axvline(hi, c="k", ls="--"); a.axvline(lo, c="k", ls="--"); a.text(hi + .1, a.get_ylim()[1] * .3, f"accept cutoff\n{lo:+.2f}/{hi:+.2f} m", fontsize=8)
a.set(xlabel="height residual z - estimated terrain (m)", ylabel="points (log)", title="(d) Residuals at round 5: FNs sit far above the (biased-low) terrain"); a.legend()
a = ax[1, 1]; x = np.arange(0, 6)
for s, c in (("0.3", "tab:green"), ("0.45", "tab:orange"), ("0.6", "tab:red")):
    m, sd = np.array(d2["seeds10_mean_sd"][s]["mean"]), np.array(d2["seeds10_mean_sd"][s]["sd"]); a.errorbar(x, m, sd, c=c, marker="o", capsize=3, label=f"slope {s}")
a.set(xticks=x, xticklabels=["PMF"] + [f"round {i}" for i in range(1, 6)], ylim=(0.45, 1.02), ylabel="recall (10 seeds, mean +/- sd)", title="(e) Recall per iteration (60 m tile, 2.2 pts/m^2)"); a.legend(); a.grid(alpha=.3)
a = ax[1, 2]; P = d3["recall_by_distance_to_uphill_edge"]; labs = list(P["pmf"].keys()); xx = np.arange(len(labs))
for k, c in (("pmf", "orange"), ("round1", "tab:blue"), ("round5", "tab:green"), ("round10", "tab:purple"), ("round25", "k")): a.plot(xx, [P[k][l] for l in labs], marker="o", c=c, label=k)
a.set(xticks=xx, xticklabels=labs, xlabel="distance to uphill tile edge (200 m tile)", ylabel="recall", title="(f) The loss is a band along the uphill edge (centre = 1.00)"); a.tick_params(axis="x", labelsize=7); a.legend(); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig("experiments/steep_slope/steep_slope_diagnosis.png", dpi=110)
