"""Sweeps that separate the hypotheses: seeds, convergence, position, density, domain size, orientation, curved terrain."""
import json, numpy as np
from experiments.steep_slope.diag import plane, setup, trace
from agent import refine

def rec(xyz, rounds=5):
    keep, xc, g0, nb = setup(xyz); r = trace(xc, g0, nb, rounds=rounds); return xc, g0, [x["labels"] for x in r]
def curved(n, size, amp_slope=0.6, lam=40.0, seed=0):
    rg = np.random.default_rng(seed); x, y = rg.uniform(0, size, (2, n)); A = amp_slope * lam / (2 * np.pi)
    return np.c_[x, y, A * np.sin(2 * np.pi * x / lam) + rg.normal(0, .03, n)]
out = {}
# (a) seeds
out["seeds10_mean_sd"] = {}
for s in (0.3, 0.45, 0.6):
    R = []
    for seed in range(10):
        xc, g0, L = rec(plane(8000, s, seed)[0]); R.append([g0.mean()] + [l.mean() for l in L])
    R = np.array(R); out["seeds10_mean_sd"][str(s)] = dict(mean=R.mean(0).round(4).tolist(), sd=R.std(0).round(4).tolist())
# (b) convergence with many rounds
xyz = plane(8000, 0.6, 0)[0]; keep, xc, g0, nb = setup(xyz); r = trace(xc, g0, nb, rounds=60)
out["rounds_to_60_slope0.6"] = {k: float(r[k - 1]["labels"].mean()) for k in (1, 2, 3, 5, 10, 20, 40, 60)}
# (c) recall by position along the slope, size 60 and size 200 (central 60 m)
def xbins(xc, lab, size, n=6): e = np.linspace(0, size, n + 1); return [float(lab[(xc[:, 0] >= e[i]) & (xc[:, 0] < e[i + 1])].mean()) for i in range(n)]
xc, g0, L = rec(plane(8000, 0.6, 0)[0]); out["recall_by_x_bin_size60(downhill->uphill)"] = dict(pmf=xbins(xc, g0, 60), round5=xbins(xc, L[4], 60))
n200 = int(2.2222 * 200 ** 2); xc, g0, L = rec(plane(n200, 0.6, 0, size=200)[0]); c = (xc[:, 0] > 70) & (xc[:, 0] < 130) & (xc[:, 1] > 70) & (xc[:, 1] < 130)
out["size200_central_60x60_recall"] = dict(pmf=float(g0[c].mean()), round5=float(L[4][c].mean()), whole_pmf=float(g0.mean()), whole_round5=float(L[4].mean()))
out["recall_by_x_bin_size200_(10 bins)"] = dict(pmf=xbins(xc, g0, 200, 10), round5=xbins(xc, L[4], 200, 10))
# (d) density
out["density_sweep_final_recall(pmf,round5)"] = {}
for s in (0.3, 0.6):
    for n in (1000, 2000, 8000, 32000):
        xc, g0, L = rec(plane(n, s, 0)[0]); out["density_sweep_final_recall(pmf,round5)"][f"slope{s}_n{n}_dens{n/3600:.2f}"] = [float(g0.mean()), float(L[4].mean())]
# (e) domain size at constant density
out["domain_size_const_density(pmf,round5)"] = {}
for size in (30, 60, 120, 200):
    xc, g0, L = rec(plane(int(2.2222 * size ** 2), 0.6, 0, size=size)[0]); out["domain_size_const_density(pmf,round5)"][str(size)] = [float(g0.mean()), float(L[4].mean())]
# (f) orientation, curved
xc, g0, L = rec(plane(8000, 0.6, 0, direction="diag")[0]); out["diagonal_tilt_slope0.6(pmf,round5)"] = [float(g0.mean()), float(L[4].mean())]
xc, g0, L = rec(curved(8000, 60)); out["sinusoid_max_slope0.6_lambda40(pmf,round5)"] = [float(g0.mean()), float(L[4].mean())]
# (g) slope sweep (flat check included)
out["slope_sweep(pmf,round5)"] = {}
for s in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8):
    xc, g0, L = rec(plane(8000, s, 0)[0]); out["slope_sweep(pmf,round5)"][str(s)] = [round(float(g0.mean()), 4), round(float(L[4].mean()), 4)]
json.dump(out, open("experiments/steep_slope/diag2.json", "w"), indent=1); print(json.dumps(out, indent=1))
