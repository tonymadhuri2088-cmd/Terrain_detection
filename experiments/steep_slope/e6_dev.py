"""DEVELOPMENT investigation on seeds 300-309 only (not the judging seeds 200-209, not ISPRS). Per-round Type I / II and monitors."""
import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from filters import remove_outliers, pmf
from experiments.steep_slope import scenes
from experiments.steep_slope.e6 import trace
def one(a):
    name, seed = a; sc = scenes.get(name, seed); xyz, truth = sc["xyz"], sc["truth"]; keep = remove_outliers(xyz); xc = xyz[keep]; tc = truth[keep]
    g0 = pmf(xc)[0]; _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]; rows = []
    for t in trace(xc, g0, nb, max_rounds=40):
        L = t["labels"]; fn = (~L & tc).sum(); fp = (L & ~tc).sum()
        rows.append(dict(scene=name, seed=seed, r=t["r"], type1=fn / max(tc.sum(), 1) * 100, type2=(fp / max((~tc).sum(), 1) * 100) if (~tc).any() else 0.0, frac_changed=t["frac_changed"], n_added=t["n_added"], step_f=t["step_contact_f"], terr_shift=t["terrain_shift_mean"]))
    return rows
if __name__ == "__main__":
    names = ["steep_s0.6_t60", "steep_s0.45_t60", "steep_s0.6_t200", "G_bigbld_low", "G_bigbld_tall", "G_bld8_flat", "G_city", "G_sine", "G_step", "G_diag0.6", "G_flat", "G_lowroof_flat", "G_step1_flat"]
    with ProcessPoolExecutor(4) as ex: R = pd.DataFrame([r for part in ex.map(one, [(n, s) for n in names for s in range(300, 310)]) for r in part])
    R.to_csv("experiments/steep_slope/results/e6_dev_trace.csv", index=False)
    pd.set_option("display.width", 220); g = R.groupby(["scene", "r"]).mean(numeric_only=True).reset_index()
    for n in names:
        s = g[(g.scene == n) & g.r.isin([1, 3, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30])]; print("\n", n); print(s[["r", "type1", "type2", "frac_changed", "n_added", "step_f", "terr_shift"]].round(4).to_string(index=False))
