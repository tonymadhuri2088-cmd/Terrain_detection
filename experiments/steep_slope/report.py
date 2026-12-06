import glob, numpy as np, pandas as pd, protocols as P
R = "experiments/steep_slope/results/"; V = ["E1b", "E1c", "E1d", "E2", "E3", "E4", "E5"]; ALL = ["B"] + V
D = pd.concat([pd.read_csv(f) for f in glob.glob(R + "synth_*_all.csv")]); bench = pd.read_json(R + "bench.jsonl", lines=True)
st = D[D.scene.str.startswith("steep_")]; g = D[D.scene.str.startswith("G_")]
cell = st.groupby(["variant", "scene"]).recall.mean().unstack(); key = [c for c in cell.columns if "s0.45" in c or "s0.6" in c]
base = P.load("baseline_v1"); res = []; per = {}
for v in ALL:
    d = P.load(f"steep_{v}"); r = dict(variant=v)
    r["steep_mean_recall(0.45,0.6)"] = cell.loc[v, key].mean(); r["steep_gain"] = r["steep_mean_recall(0.45,0.6)"] - cell.loc["B", key].mean(); r["steep_worst_cell_delta"] = (cell.loc[v, key] - cell.loc["B", key]).min()
    s = st[(st.variant == v) & (st.scene.str.contains("s0.45|s0.6"))]
    for c in ("recall_uphill_edge", "recall_interior", "terr_bias", "terr_rmse"): r[c] = s[c].mean()
    fl = g[(g.variant == v) & (g.scene == "G_flat")].f1.mean(); r["flat_F1"] = fl; r["flat_F1_delta"] = fl - g[(g.variant == "B") & (g.scene == "G_flat")].f1.mean()
    gv = g[g.variant == v].groupby("scene").mean(numeric_only=True); gb = g[g.variant == "B"].groupby("scene").mean(numeric_only=True)
    r["guard_max_leak_increase_pts"] = float(((gv.type2 - gb.type2) * 100).max(skipna=True)); r["guard_max_TypeI_increase_pts"] = float(((gv.type1 - gb.type1) * 100).max())
    hill = [c for c in gv.columns if c.startswith("recall_") and c not in ("recall_uphill_edge", "recall_interior", "recall_roof")]
    r["guard_max_hillside_recall_drop_pts"] = float(max(((gb[c] - gv[c]) * 100).max() for c in hill))
    for kind in ("LOSO", "LOSO-site"):
        a = P.protocol(d, "agent", kind); b = P.protocol(base, "agent", kind); q = P.paired(a, b); diff = (a.f1.values - b.f1.values) * 100; tag = kind.replace("LOSO-site", "site")
        r[f"{tag}_F1"] = a.f1.mean() * 100; r[f"{tag}_dF1"] = q["mean_diff"]; r[f"{tag}_CIlo"] = q["ci_lo"]; r[f"{tag}_worst"] = diff.min(); r[f"{tag}_TypeI"] = a.type1.mean() * 100; r[f"{tag}_TypeII"] = a.type2.mean() * 100
        r[f"{tag}_dTypeII"] = (a.type2.mean() - b.type2.mean()) * 100
        if kind == "LOSO": per[v] = a.set_index("sample")[["precision", "recall", "f1", "type1", "type2"]]
    for ds in ("samp11", "usgs", "steep200"):
        b0 = bench[(bench.variant == "B") & (bench.dataset == ds)].iloc[0]; b1 = bench[(bench.variant == v) & (bench.dataset == ds)].iloc[0]
        r[f"time_x_{ds}"] = b1.sec_median / b0.sec_median; r[f"mem_x_{ds}"] = b1.peak_rss_MB / b0.peak_rss_MB
    # rule
    c1 = r["steep_gain"] >= 0.02 and r["steep_worst_cell_delta"] >= -0.005
    c2 = r["flat_F1_delta"] >= -0.002 and r["LOSO_dF1"] >= -0.2 and r["site_dF1"] >= -0.2 and r["LOSO_CIlo"] > -1.0 and r["site_CIlo"] > -1.0 and r["LOSO_worst"] >= -2.0 and r["site_worst"] >= -2.0 and r["LOSO_dTypeII"] <= 0.5 and r["site_dTypeII"] <= 0.5
    c3 = r["guard_max_leak_increase_pts"] <= 0.5 and r["guard_max_hillside_recall_drop_pts"] <= 0.5 and r["guard_max_TypeI_increase_pts"] <= 0.5
    r.update(rule1_steep=c1, rule2_flat_ISPRS=c2, rule3_guards=c3, rule4_protocol=True, promote=(c1 and c2 and c3) if v != "B" else None); res.append(r)
T = pd.DataFrame(res).set_index("variant"); T.to_csv(R + "comparison_full.csv")
cols = ["steep_mean_recall(0.45,0.6)", "recall_uphill_edge", "recall_interior", "terr_bias", "terr_rmse", "flat_F1", "LOSO_F1", "LOSO_dF1", "site_dF1", "LOSO_TypeI", "LOSO_TypeII", "LOSO_worst", "guard_max_leak_increase_pts", "guard_max_hillside_recall_drop_pts", "guard_max_TypeI_increase_pts", "time_x_samp11", "mem_x_samp11", "rule1_steep", "rule2_flat_ISPRS", "rule3_guards", "promote"]
open(R + "comparison_table.md", "w").write(T[cols].round(4).T.to_markdown())
with open(R + "isprs_per_sample_loso.md", "w") as f:
    for v in ALL: f.write(f"\n### {v}: per-sample LOSO (agent)\n\n" + per[v].round(4).to_markdown() + "\n")
M = pd.DataFrame({v: (per[v].f1 - per["B"].f1) * 100 for v in V}).round(2); M.to_csv(R + "isprs_per_sample_dF1.csv"); print(T[cols].round(3).T.to_string()); print(M.to_string())
