"""Per-round Type I / II for baseline (round 5), E5 (convergence) and E6 on judging seeds 200-209 and on ISPRS (default config). Also verifies that the simulated E6 stop equals refine_e6."""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from filters import remove_outliers, pmf
from lasio import read_txt
from evalkit import NAMES
from experiments.steep_slope import scenes
from experiments.steep_slope.e6 import trace, refine_e6
def e6_stop(tr, base=5, fmax=0.02, min_added=20, tol=1e-4):
    for t in tr:
        r = t["r"]
        if r <= base: continue
        if t["n_added"] >= min_added and t["step_contact_f"] > fmax: return r - 1, "step_contact"
        if t["frac_changed"] < tol: return r, "converged"
    return tr[-1]["r"], "max"
def one(a):
    kind, name, seed = a
    if kind == "isprs": xyz, truth = read_txt(f"data/reference/{name}.txt")
    else: sc = scenes.get(name, seed); xyz, truth = sc["xyz"], sc["truth"]
    keep = remove_outliers(xyz); xc = xyz[keep]; tc = truth[keep]; g0 = pmf(xc)[0]; _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    tr = trace(xc, g0, nb, max_rounds=60); s6, why = e6_stop(tr); inf = {}; L6 = refine_e6(xc, g0, nb, info=inf); ok = (L6 == tr[s6 - 1]["labels"]).all() and inf["rounds_used"] == s6
    s5 = next(t["r"] for t in tr if t["frac_changed"] < 1e-4 and t["r"] > 5) if any(t["frac_changed"] < 1e-4 and t["r"] > 5 for t in tr) else tr[-1]["r"]
    rows = []
    for t in tr:
        L = t["labels"]; fn = (~L & tc).sum(); fp = (L & ~tc).sum()
        rows.append(dict(kind=kind, scene=name, seed=seed, r=t["r"], type1=fn / max(tc.sum(), 1) * 100, type2=(fp / max((~tc).sum(), 1) * 100) if (~tc).any() else 0.0, e6_stop=s6, e5_stop=s5, e6_why=why, e6_equiv=bool(ok)))
    return rows
if __name__ == "__main__":
    names = ["steep_s0.6_t60", "steep_s0.45_t60", "steep_s0.6_t200", "G_bigbld_low", "G_bigbld_tall", "G_diag0.6", "G_step", "G_city", "G_lowroof_flat", "G_sine"]
    tasks = [("syn", n, s) for n in names for s in scenes.SEEDS] + [("isprs", n, 0) for n in NAMES]
    with ProcessPoolExecutor(4) as ex: R = pd.DataFrame([r for p in ex.map(one, tasks, chunksize=1) for r in p])
    R.to_csv("experiments/steep_slope/results/e6_rounds.csv", index=False); print("simulated E6 stop equals refine_e6 in all runs:", bool(R.e6_equiv.all()))
    pd.set_option("display.width", 200)
    for n in ["steep_s0.6_t60", "G_bigbld_low", "G_diag0.6"]:
        g = R[R.scene == n].groupby("r")[["type1", "type2"]].mean().loc[[1, 3, 5, 6, 7, 8, 10, 15, 20, 25]]; print("\n", n, "(mean over seeds)  E6 stop mean", R[R.scene == n].groupby("seed").e6_stop.first().mean().round(1)); print(g.round(2).T.to_string())
    I = R[R.kind == "isprs"]; g = I.groupby("r")[["type1", "type2"]].mean(); print("\nISPRS default config, mean over 15 samples\n", g.loc[[1, 3, 5, 6, 8, 10, 15, 20, 30]].round(2).T.to_string()); print(I.groupby("scene")[["e6_stop", "e5_stop"]].first().T.to_string()); print(I.groupby("scene").e6_why.first().value_counts().to_string())
