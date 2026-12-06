"""All final research figures -> docs/figures/figNN_*.png (+ .pdf). PYTHONPATH=. python final/make_figures.py [1..8|all]
Conventions: lengths in metres, rates in %, F1 in %; colours: PMF grey, proposed agent blue, E5 orange, E6 green.
Error-map colours: grey = ground kept, green = non-ground rejected (both correct); red = ground wrongly rejected (Type I); blue = object kept as ground (Type II).
Classification uses the production default Config (rounds 5, sigma 0.2, beta 0.1) for both PMF (rounds=0) and agent."""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D
plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 10, "axes.labelsize": 9.5, "legend.fontsize": 8.5, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100})
C = dict(PMF="#8c8c8c", agent="#1f6fb4", E5="#e08a1e", E6="#2a9d5c", TP="#d9d9d9", TN="#52b06a", FN="#d62728", FP="#1f4fd8")
D = "docs/figures/"

def save(fig, name):
    fig.savefig(D + name + ".png", dpi=150, bbox_inches="tight"); fig.savefig(D + name + ".pdf", bbox_inches="tight"); plt.close(fig); print("wrote", name)

def load(name):
    from lasio import read_txt, read_las
    return read_txt(f"data/reference/{name}.txt") if name.startswith("samp") else read_las("data/usgs/tile_crop.las")

def predict(xyz):
    from pipeline import classify, Config
    return classify(xyz, Config(rounds=0))[0], classify(xyz, Config())[0]

def errmap(ax, xyz, ref, pred, title):
    xyz = xyz - np.r_[xyz[:, :2].min(0), 0]        # local coordinates (m from the south-west corner): raw UTM / Albers values are unreadable
    cat = np.where(ref & pred, 0, np.where(~ref & ~pred, 1, np.where(ref & ~pred, 2, 3)))
    for k, c, s in ((0, C["TP"], 1.0), (1, C["TN"], 1.0), (2, C["FN"], 3.0), (3, C["FP"], 3.0)): ax.scatter(xyz[cat == k, 0], xyz[cat == k, 1], s=s, c=c, lw=0, rasterized=True)
    t1 = 100 * (ref & ~pred).sum() / ref.sum(); t2 = 100 * (~ref & pred).sum() / (~ref).sum(); f1 = 200 * (ref & pred).sum() / (ref.sum() + pred.sum())
    ax.set_title(f"{title}\nF1 {f1:.1f}%  Type I {t1:.1f}%  Type II {t2:.1f}%", fontsize=9); ax.set_aspect("equal"); ax.set_xlabel("Easting offset (m)"); ax.set_ylabel("Northing offset (m)")

def legend_err(fig, y=-0.02):
    fig.legend([Line2D([], [], marker="o", ls="", c=C[k], ms=6) for k in ("TP", "TN", "FN", "FP")], ["ground kept (correct)", "non-ground rejected (correct)", "ground rejected (Type I)", "object kept as ground (Type II)"], loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, y))

def fig1():
    fig, ax = plt.subplots(figsize=(13, 5.6)); ax.axis("off"); ax.set_xlim(0, 13.3); ax.set_ylim(0, 5.6)
    def box(x, y, w, h, t, fc="#eaf1f8", ec="#1f6fb4", bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.08", fc=fc, ec=ec, lw=1.4)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.7, fontweight="bold" if bold else None, wrap=True)
    def arr(x0, y0, x1, y1, t=None): ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=13, lw=1.3, color="#444")); t and ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, t, ha="center", fontsize=7.8, color="#444")
    box(0.1, 3.9, 1.9, 1.0, "Input\nLAS / LAZ / ISPRS txt\n(X, Y, Z [, class])", "#f4f4f4", "#777")
    box(2.5, 3.9, 1.9, 1.0, "Validation\nNaN / duplicates /\nmin 50 points; drop\nnoise classes 7, 18")
    box(4.9, 3.9, 1.9, 1.0, "Outlier removal\n|z - median of 8 nbrs|\n> max(30 MAD, 15 m)")
    box(7.3, 3.9, 2.0, 1.0, "PMF initial ground\nmorphological opening,\nwindows 3 ... 33 m,\ndh0 = 0.3 m, slope 0.15", "#f4f4f4", "#777")
    for x0, x1 in ((2.0, 2.5), (4.4, 4.9), (6.8, 7.3)): arr(x0, 4.4, x1, 4.4)
    ax.add_patch(FancyBboxPatch((2.5, 0.55), 6.8, 2.85, boxstyle="round,pad=0.04,rounding_size=0.1", fc="#fbfdff", ec="#1f6fb4", lw=2)); ax.text(5.9, 3.17, "Terrain-estimation agent  (5 rounds)", ha="center", fontsize=10, fontweight="bold", color="#1f6fb4")
    box(2.75, 1.85, 1.9, 0.95, "1. Terrain estimate\nIDW of 6 nearest\nground points", ); box(5.0, 1.85, 1.95, 0.95, "2. Residual r = z - terrain\nground: N(0, 0.2 m)\nobject: flat prior"); box(7.25, 1.85, 1.9, 0.95, "3. ICM labelling\nPotts term, beta 0.1\n(<= 6 sweeps)")
    arr(4.65, 2.32, 5.0, 2.32); arr(6.95, 2.32, 7.25, 2.32); ax.annotate("", xy=(3.7, 1.85), xytext=(8.2, 1.85), arrowprops=dict(arrowstyle="-|>", connectionstyle="arc3,rad=-0.28", lw=1.3, color="#444")); ax.text(5.9, 0.78, "new ground labels -> re-estimate terrain (x5)", ha="center", fontsize=8.3, color="#444")
    arr(8.3, 3.9, 8.3, 3.4); ax.text(8.45, 3.6, "initial labels", fontsize=7.8, color="#444")
    box(9.9, 1.85, 1.5, 0.95, "DTM\nlinear TIN +\nnearest fill, 1 m", "#eaf6ee", "#2a9d5c"); arr(9.15, 2.32, 9.9, 2.32, "ground")
    box(11.65, 3.0, 1.55, 0.8, "classified.las\n(class 2 = ground)", "#eaf6ee", "#2a9d5c"); box(11.65, 1.85, 1.55, 0.8, "dtm.tif\n(CRS, NoData)", "#eaf6ee", "#2a9d5c"); box(11.65, 0.7, 1.55, 0.8, "report.json\nresult.png", "#eaf6ee", "#2a9d5c")
    arr(11.4, 2.32, 11.65, 2.25); arr(10.65, 2.8, 11.65, 3.2); arr(10.65, 1.85, 11.65, 1.15)
    box(9.9, 4.3, 3.3, 0.9, "Evaluation (separate from prediction):\nPrecision / recall / F1, Type I / II,\nLOSO and LOSO-site protocols", "#fff6e5", "#e08a1e"); ax.text(11.5, 4.02, "labels used only here", ha="center", fontsize=7.8, color="#a05c00")
    ax.set_title("Fig. 1  System architecture: PMF initialisation followed by a terrain-estimation (MRF / ICM) agent", loc="left", fontsize=11, pad=4)
    save(fig, "fig01_architecture")

def fig2():
    fig, ax = plt.subplots(2, 3, figsize=(15, 9.6))
    for r, s in enumerate(("samp41", "samp22")):
        xyz, ref = load(s); p, a = predict(xyz); sc = ax[r, 0].scatter(xyz[:, 0] - xyz[:, 0].min(), xyz[:, 1] - xyz[:, 1].min(), c=xyz[:, 2], s=1, cmap="terrain", lw=0, rasterized=True); plt.colorbar(sc, ax=ax[r, 0], shrink=0.75, label="Height z (m)")
        ax[r, 0].set_title(f"{s}: raw points (all returns)"); ax[r, 0].set_aspect("equal"); ax[r, 0].set_xlabel("Easting offset (m)"); ax[r, 0].set_ylabel("Northing offset (m)")
        errmap(ax[r, 1], xyz, ref, p, f"{s}: PMF alone"); errmap(ax[r, 2], xyz, ref, a, f"{s}: PMF + agent (proposed)")
    legend_err(fig); fig.suptitle("Fig. 2  PMF versus the proposed classification, production defaults (the two samples where the agent gains most)", x=0.01, ha="left", fontsize=11.5); fig.tight_layout(rect=(0, 0.03, 1, 0.97)); save(fig, "fig02_pmf_vs_proposed")

def dtm_panel(ax, arr, extent, title, cmap, vmin, vmax, label):
    im = ax.imshow(arr, origin="lower", extent=extent, cmap=cmap, vmin=vmin, vmax=vmax); ax.set_title(title, fontsize=9); ax.set_xlabel("Easting offset (m)"); ax.set_ylabel("Northing offset (m)"); plt.colorbar(im, ax=ax, shrink=0.78, label=label)

def fig3():
    from dtm import build_dtm
    fig, ax = plt.subplots(2, 3, figsize=(15.5, 9.4))
    for r, (s, lim) in enumerate((("samp41", 3.0), ("usgs", 1.0))):
        xyz, ref = load(s); p, a = predict(xyz); from filters import remove_outliers; k = remove_outliers(xyz); xyz, ref, p, a = xyz[k], ref[k], p[k], a[k]
        b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0)); R, _ = build_dtm(xyz[ref], 1.0, b); Pm, _ = build_dtm(xyz[p], 1.0, b); Ag, _ = build_dtm(xyz[a], 1.0, b); ext = (0, b[2] - b[0], 0, b[3] - b[1]); nm = "ISPRS " + s if s != "usgs" else "USGS 3DEP tile (250 m window)"
        dtm_panel(ax[r, 0], R, ext, f"{nm}: reference-ground DTM", "terrain", None, None, "Height z (m)")
        for c, (arr, t) in enumerate(((Pm - R, "PMF DTM minus reference DTM"), (Ag - R, "Proposed DTM minus reference DTM"))):
            e = arr[5:-5, 5:-5]; dtm_panel(ax[r, 1 + c], arr, ext, f"{t}\nRMSE {np.sqrt(np.mean(e**2)):.2f} m (5 m border excluded)", "RdBu_r", -lim, lim, "Difference (m)")
    fig.suptitle("Fig. 3  DTM comparison (1 m grid). Reference = DTM interpolated from labelled ground, NOT independent terrain truth (see validation audit)", x=0.01, ha="left", fontsize=11); fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, "fig03_dtm_comparison")

def fig4():
    fig, ax = plt.subplots(1, 3, figsize=(15, 6.1), gridspec_kw={"width_ratios": [0.55, 1, 1]})
    for i, (s, t) in enumerate((("samp11", "samp11: very large buildings kept as ground"), ("samp53", "samp53: steep embankment / breakline removed"), ("usgs", "USGS tile: dense forest vs vendor labels"))):
        xyz, ref = load(s); _, a = predict(xyz); errmap(ax[i], xyz, ref, a, t)
    legend_err(fig, -0.04); fig.suptitle("Fig. 4  Error maps of the proposed method (production defaults)", x=0.01, ha="left", fontsize=11.5); fig.tight_layout(rect=(0, 0.04, 1, 0.95)); save(fig, "fig04_error_maps")

def fig5():
    import protocols as P
    base = P.load("baseline_v1"); rows = [("PMF", P.protocol(base, "PMF", "LOSO"), C["PMF"]), ("Proposed\n(5 rounds)", P.protocol(base, "agent", "LOSO"), C["agent"])]
    for lab, run, c in (("E1d\nplane", "steep_E1d", "#b9a4d6"), ("E5\nconverge", "steep_E5", C["E5"]), ("E6\nadaptive", "steep_E6", C["E6"])): rows.append((lab, P.protocol(P.load(run), "agent", "LOSO"), c))
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.6)); x = np.arange(len(rows)); b2 = rows[1][1].type2.mean() * 100
    for j, (key, nm) in enumerate((("type1", "Type I: ground wrongly rejected (%)"), ("type2", "Type II: objects kept as ground (%)"))):
        v = [r[1][key].mean() * 100 for r in rows]; ax[j].bar(x, v, color=[r[2] for r in rows]); ax[j].set_xticks(x); ax[j].set_xticklabels([r[0] for r in rows]); ax[j].set_ylabel(nm); [ax[j].text(i, val + 0.1, f"{val:.2f}", ha="center", fontsize=8.5) for i, val in enumerate(v)]
    ax[1].axhline(b2 + 0.5, c="k", ls="--", lw=1, label="acceptance limit: proposed + 0.5 pt"); ax[1].legend(loc="upper right", fontsize=8)
    fig.suptitle("Fig. 5  Type I / Type II error, held-out (leave-one-sample-out, mean of 15 ISPRS samples)", x=0.01, ha="left", fontsize=11); fig.tight_layout(rect=(0, 0, 1, 0.93)); save(fig, "fig05_type1_type2")

def fig6():
    S = pd.read_csv("docs/tables/per_sample_loso_baseline.csv", index_col=0); x = np.arange(len(S)); fig, ax = plt.subplots(figsize=(12.5, 4.8))
    ax.bar(x - 0.2, S.PMF_F1, 0.4, color=C["PMF"], label=f"PMF (mean {S.PMF_F1.mean():.2f}%)"); ax.bar(x + 0.2, S.agent_F1, 0.4, color=C["agent"], label=f"Proposed (mean {S.agent_F1.mean():.2f}%)")
    for i, d in enumerate(S.dF1): ax.text(i + 0.2, S.agent_F1.iloc[i] + 0.25, f"{d:+.1f}", ha="center", fontsize=7.8, color="#14507f" if d >= 0 else "#b02020")
    ax.set_xticks(x); ax.set_xticklabels(S.index, rotation=45); ax.set_ylim(84, 100.5); ax.set_ylabel("Held-out F1 (%)"); ax.set_xlabel("ISPRS sample"); ax.legend(loc="lower right")
    ax.set_title("Fig. 6  Per-sample F1, leave-one-sample-out (numbers above bars: proposed minus PMF, F1 points; better on 10 of 15, Wilcoxon p = 0.026)", loc="left", fontsize=10.5); save(fig, "fig06_per_sample_f1")

def fig7():
    from experiments.steep_slope.diag import plane, setup, trace
    d2 = json.load(open("experiments/steep_slope/diag2.json")); d3 = json.load(open("experiments/steep_slope/diag3.json")); S = 0.6
    xyz, tz = plane(8000, S, 0); keep, xc, g0, nb = setup(xyz); R = trace(xc, g0, nb, rounds=5); fin = R[4]["labels"]
    fig, ax = plt.subplots(2, 3, figsize=(16, 9))
    a = ax[0, 0]; st = np.abs(xc[:, 1] - 30) < 1.5; o = np.argsort(xc[st, 0]); xs = xc[st, 0][o]
    a.scatter(xc[st, 0][fin[st]], xc[st, 2][fin[st]], s=5, c=C["TP"], label="ground kept", lw=0); a.scatter(xc[st, 0][~fin[st]], xc[st, 2][~fin[st]], s=9, c=C["FN"], label="ground rejected (Type I)", lw=0)
    a.plot(xs, S * xs, "k--", lw=1, label="true terrain"); a.plot(xs, R[4]["terr"][st][o], c=C["agent"], lw=1.6, label="estimated terrain, round 5"); a.set(xlabel="Distance uphill x (m)", ylabel="Height z (m)", title="(a) Cross-section, slope 0.6 (31 deg): estimate lags the true terrain"); a.legend(fontsize=8)
    a = ax[0, 1]; ss = d2["slope_sweep(pmf,round5)"]; k = list(ss); a.plot([float(i) for i in k], [ss[i][0] for i in k], "o-", c=C["PMF"], label="PMF"); a.plot([float(i) for i in k], [ss[i][1] for i in k], "o-", c=C["agent"], label="PMF + agent, round 5")
    a.set(xlabel="Terrain slope (rise / run)", ylabel="Ground recall", ylim=(0.3, 1.03), title="(b) Recall vs slope (60 m tile, 2.2 pts/m$^2$)"); a.legend()
    a = ax[0, 2]; x = np.arange(6)
    for s, c in (("0.3", "#2a9d5c"), ("0.45", "#e08a1e"), ("0.6", "#d62728")): m, sd = np.array(d2["seeds10_mean_sd"][s]["mean"]), np.array(d2["seeds10_mean_sd"][s]["sd"]); a.errorbar(x, m, sd, c=c, marker="o", capsize=3, label=f"slope {s}")
    a.set(xticks=x, xticklabels=["PMF"] + [f"r{i}" for i in range(1, 6)], xlabel="Stage", ylabel="Ground recall (10 seeds, mean $\\pm$ sd)", title="(c) Recall per iteration", ylim=(0.45, 1.02)); a.legend()
    a = ax[1, 0]; Pd = d3["recall_by_distance_to_uphill_edge"]; labs = list(Pd["pmf"]); xx = np.arange(len(labs))
    for k_, c in (("pmf", C["PMF"]), ("round1", "#6baed6"), ("round5", C["agent"]), ("round10", C["E5"]), ("round25", "k")): a.plot(xx, [Pd[k_][l] for l in labs], marker="o", c=c, label={"pmf": "PMF", "round1": "round 1", "round5": "round 5 (production)", "round10": "round 10", "round25": "round 25"}[k_])
    a.set(xticks=xx, xticklabels=labs, xlabel="Distance to uphill tile edge (200 m tile, slope 0.6)", ylabel="Ground recall", title="(d) The loss is a band along the uphill edge"); a.tick_params(axis="x", labelrotation=40); a.legend(fontsize=8)
    a = ax[1, 1]; dm = d2["domain_size_const_density(pmf,round5)"]; k = list(dm); a.plot([float(i) for i in k], [dm[i][0] for i in k], "o-", c=C["PMF"], label="PMF"); a.plot([float(i) for i in k], [dm[i][1] for i in k], "o-", c=C["agent"], label="round 5"); a.set(xlabel="Tile side (m)", ylabel="Ground recall", xscale="log", xticks=[30, 60, 120, 200], xticklabels=["30", "60", "120", "200"], title="(e) Larger tiles lose a smaller share (slope 0.6)"); a.minorticks_off(); a.legend()
    a = ax[1, 2]; ds = d2["density_sweep_final_recall(pmf,round5)"]
    for sl, c in (("0.3", "#2a9d5c"), ("0.6", "#d62728")):
        ks = [k for k in ds if k.startswith(f"slope{sl}_")]; dens = [float(k.split("dens")[1]) for k in ks]; a.plot(dens, [ds[k][1] for k in ks], "o-", c=c, label=f"slope {sl}, round 5")
    a.set(xlabel="Point density (pts/m$^2$)", ylabel="Ground recall", xscale="log", title="(f) Density has a minor effect compared with slope"); a.legend()
    fig.suptitle("Fig. 7  Steep-slope diagnosis: PMF rejects the uphill edge band and the terrain estimate converges only ~1 m per round", x=0.01, ha="left", fontsize=11.5); fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, "fig07_steep_slope_diagnosis")

def fig8():
    R = pd.read_csv("experiments/steep_slope/results/e6_rounds.csv"); syn = R[R.kind == "syn"]
    def curve(sc, col):
        out = []
        for sd, g in syn[syn.scene == sc].groupby("seed"): out.append(g.set_index("r")[col].reindex(range(1, 31)).ffill())
        return pd.concat(out, axis=1).mean(1)
    fig, ax = plt.subplots(1, 3, figsize=(17, 4.9))
    a = ax[0]; c1 = curve("steep_s0.6_t60", "type1"); a.plot(c1.index, c1.values, c=C["E5"], lw=2, label="E5 / E6 on slope 0.6 (both ~24 rounds)"); a.axvline(5, c="k", ls=":"); a.text(5.3, c1.max() * 0.93, "production: 5 rounds", fontsize=8)
    a.set(xlabel="Round", ylabel="Type I: ground wrongly rejected (%)", title="(a) Steep slope: more rounds recover ground"); a.legend()
    a = ax[1]; c2 = curve("G_bigbld_low", "type2"); a.plot(c2.index, c2.values, c="#7b3294", lw=2, label="low roof on slope (mean of 10 seeds)"); stop = syn[syn.scene == "G_bigbld_low"].groupby("seed").e6_stop.first()
    a.scatter(stop.values, [curve("G_bigbld_low", "type2").loc[min(int(s), 30)] for s in stop.values], c=C["E6"], s=28, zorder=3, label="E6 stop (one per seed)"); a.axvline(5, c="k", ls=":")
    a.set(xlabel="Round", ylabel="Roof leakage = Type II (%)", title="(b) Low roof: more rounds leak more"); a.legend(loc="lower right")
    a = ax[2]; T = pd.read_csv("docs/tables/protocol_all_runs.csv"); T = T[T.protocol == "LOSO"]; gain = {"steep_E1b": .086, "steep_E1c": .007, "steep_E1d": .078, "steep_E2": .086, "steep_E3": -.001, "steep_E4": .002, "steep_E5": .086, "steep_E6": .0856}
    OFF = {"steep_E5": (8, 9), "steep_E6": (8, -14)}
    for r_, g in gain.items():
        d = T[T.run == r_].iloc[0]; col = C["E5"] if r_ == "steep_E5" else C["E6"] if r_ == "steep_E6" else "#777"; a.scatter(g, d.dTypeII, s=70, c=col, zorder=3); a.annotate(r_.replace("steep_", ""), (g, d.dTypeII), textcoords="offset points", xytext=OFF.get(r_, (6, 4)), fontsize=8.5)
    a.axhline(0.5, c="k", ls="--", lw=1); a.axvline(0.02, c="k", ls=":", lw=1); a.text(-0.003, 0.54, "Type II limit +0.5 pt", fontsize=8); a.text(0.0215, -0.95, "min. steep gain 0.02", fontsize=8, rotation=90)
    a.set(xlabel="Steep-slope recall gain (synthetic, slopes 0.45 and 0.6)", ylabel="Change in held-out Type II (pts, ISPRS LOSO)", title="(c) Steep gain vs Type II change: every variant fails a criterion"); 
    fig.suptitle("Fig. 8  E5 / E6 trade-off: iterations buy steep-slope recall and pay in roof leakage and Type II", x=0.01, ha="left", fontsize=11.5); fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, "fig08_e5_e6_tradeoff")

if __name__ == "__main__":
    which = sys.argv[1:] or ["all"]; fs = dict(zip("12345678", (fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8)))
    for w in (fs if which == ["all"] else which): fs[w]()
