"""Regenerates every number table used in docs/ from the stored grids (no classification is run here).
PYTHONPATH=. python final/make_tables.py  -> docs/tables/*.md|csv"""
import json, numpy as np, pandas as pd, protocols as P
from evalkit import NAMES
T = "docs/tables/"; runs = ["baseline_v1", "A1_self_exclude", "A2_adapt_0.5", "A2_adapt_1.0", "A3_below_2", "A3_below_4", "A3_below_10"] + [f"steep_{v}" for v in ("E1b", "E1c", "E1d", "E2", "E3", "E4", "E5", "E6")]
base = P.load("baseline_v1"); rows = []
for r in runs:
    d = P.load(r)
    for kind in ("LOSO", "LOSO-site"):
        a = P.protocol(d, "agent", kind); b = P.protocol(base, "agent", kind); q = P.paired(a, b)
        rows.append(dict(run=r, protocol=kind, F1=a.f1.mean() * 100, TypeI=a.type1.mean() * 100, TypeII=a.type2.mean() * 100, dF1=q["mean_diff"], CI_lo=q["ci_lo"], CI_hi=q["ci_hi"], wins=q["wins"], losses=q["losses"], p=q["p"], worst_sample_dF1=((a.f1.values - b.f1.values) * 100).min(), dTypeII=(a.type2.mean() - b.type2.mean()) * 100))
E = pd.DataFrame(rows).round(3); E.to_csv(T + "protocol_all_runs.csv", index=False); open(T + "protocol_all_runs.md", "w").write(E.to_markdown(index=False))
# baseline: PMF vs agent under each protocol
rows = []
for kind in ("fixed", "LOSO", "LOSO-site"):
    for m in ("PMF", "agent"):
        s = P.summary_row(P.protocol(base, m, kind)); rows.append(dict(protocol=kind, method=m, F1=s["F1_mean"] * 100, F1_sd=s["F1_std"] * 100, TypeI=s["TypeI_mean"], TypeII=s["TypeII_mean"], total=s["Total_mean"]))
B = pd.DataFrame(rows).round(3); B.to_csv(T + "baseline_vs_pmf.csv", index=False); open(T + "baseline_vs_pmf.md", "w").write(B.to_markdown(index=False))
q = P.paired(P.protocol(base, "agent", "LOSO"), P.protocol(base, "PMF", "LOSO")); open(T + "baseline_vs_pmf_paired.json", "w").write(json.dumps({k: float(v) for k, v in q.items()}, indent=1))
# per sample (LOSO)
a = P.protocol(base, "agent", "LOSO").set_index("sample"); b = P.protocol(base, "PMF", "LOSO").set_index("sample")
S = pd.DataFrame({"PMF_F1": b.f1 * 100, "agent_F1": a.f1 * 100, "dF1": (a.f1 - b.f1) * 100, "PMF_TypeI": b.type1 * 100, "agent_TypeI": a.type1 * 100, "PMF_TypeII": b.type2 * 100, "agent_TypeII": a.type2 * 100}).round(2)
S.to_csv(T + "per_sample_loso_baseline.csv"); open(T + "per_sample_loso_baseline.md", "w").write(S.to_markdown())
# ablation: grid-level marginal effects (mean F1 over 15 samples, all 76 configs)
g = base.copy(); g["sigma"] = g.cfg.map(lambda s: json.loads(s).get("sigma")); g["beta"] = g.cfg.map(lambda s: json.loads(s).get("beta")); ag = g[g.rounds > 0]
ab = {"plain PMF (mean of 4 settings)": g[g.rounds == 0].f1.mean() * 100}
for c in ("rounds", "sigma", "beta"):
    for k, v in ag.groupby(c).f1.mean().items(): ab[f"{c} = {k}"] = v * 100
A = pd.Series(ab).round(2).rename("mean F1 over 15 samples (all other settings averaged)"); A.to_csv(T + "ablation_marginals.csv"); open(T + "ablation_marginals.md", "w").write(A.to_markdown())
print(B.to_string(index=False)); print(q); print(S.to_string()); print(A.to_string()); print(E[E.protocol == "LOSO"][["run", "F1", "TypeI", "TypeII", "dF1", "wins", "losses", "p", "worst_sample_dF1"]].to_string(index=False))

# per-sample LOSO F1 change of every run versus production (replaces the ad-hoc table that produced e6_isprs_per_sample.csv)
ps = {}
for r in runs[1:]:
    x = P.protocol(P.load(r), "agent", "LOSO").set_index("sample"); ps[r.replace("steep_", "")] = ((x.f1 - a.f1) * 100).round(2)
pd.DataFrame(ps).to_csv(T + "per_sample_dF1_all_runs.csv"); open(T + "per_sample_dF1_all_runs.md", "w").write(pd.DataFrame(ps).to_markdown())
old = pd.read_csv("experiments/steep_slope/results/e6_isprs_per_sample.csv", index_col=0); new = pd.DataFrame(ps)
print("consistency with earlier E5/E6 per-sample table: max |diff| E6 =", float((old.E6_dF1 - new.E6).abs().max()), " E5 =", float((old.E5_dF1 - new.E5).abs().max()))
