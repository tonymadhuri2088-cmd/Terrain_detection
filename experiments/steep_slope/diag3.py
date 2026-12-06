"""Tests the two mechanisms found by diag/diag2: (M1) PMF loses the uphill edge band; (M2) the agent regrows a rejected band
at a fixed rate ~ cutoff/slope metres per round. Diagnostic copies only; production filters untouched."""
import json, numpy as np
from scipy.ndimage import grey_opening
from experiments.steep_slope.diag import plane, setup, trace, cutoffs
from filters import _grid, _min_surface

def pmf_mode(xyz, mode, cell=1.0, max_window=33.0, slope=0.15, dh0=0.3, dh_max=3.0):
    ix, iy, shape = _grid(xyz, cell); prev = _min_surface(xyz, ix, iy, shape); windows = [3]
    while windows[-1] * cell < max_window: windows.append(2 * windows[-1] - 1 if len(windows) < 3 else windows[-1] + 4)
    ok = np.ones(len(xyz), bool)
    for w in windows:
        op = grey_opening(prev, size=(w, w), mode=mode); dh = min(dh_max, dh0 + slope * (w - 3) * cell) if w > 3 else dh0
        ok &= (xyz[:, 2] - op[iy, ix]) <= dh; prev = op
    return ok

out = {}; S, size = 0.6, 200
xyz, tz = plane(int(2.2222 * size ** 2), S, 0, size=size); keep, xc, g0, nb = setup(xyz); d_edge = size - xc[:, 0]
bins = [(0, 2), (2, 5), (5, 10), (10, 16), (16, 20), (20, 30), (30, 60), (60, 120)]
def prof(l): return {f"{a}-{b}m": round(float(l[(d_edge >= a) & (d_edge < b)].mean()), 3) for a, b in bins}
R = trace(xc, g0, nb, rounds=25)
out["recall_by_distance_to_uphill_edge"] = {"pmf": prof(g0), "round1": prof(R[0]["labels"]), "round5": prof(R[4]["labels"]), "round10": prof(R[9]["labels"]), "round25": prof(R[24]["labels"])}
# M1: boundary mode of the opening (diagnostic: how PMF itself behaves with other boundary conditions)
for mode in ("reflect", "nearest", "mirror"):
    g = pmf_mode(xc, mode); out[f"pmf_mode_{mode}"] = dict(whole=float(g.mean()), uphill_edge_0_16m=float(g[d_edge < 16].mean()), downhill_edge_0_16m=float(g[xc[:, 0] < 16].mean()), centre=float(g[(xc[:, 0] > 70) & (xc[:, 0] < 130)].mean()))
assert (pmf_mode(xc, "reflect") == g0).all()
# M2: controlled band regrowth. oracle labels everywhere except a band of width W on the uphill side of a big plane.
x_all = xc[:, 0]; res = {}
for slope in (0.3, 0.6):
    xyz2, _ = plane(int(2.2222 * 100 ** 2), slope, 1, size=100); _, xc2, _, nb2 = setup(xyz2)
    for W in (4, 8, 16):
        init = ~((xc2[:, 0] > 40) & (xc2[:, 0] < 40 + W))           # reject band [40, 40+W]; the area uphill of it is ground again
        Rr = trace(xc2, init, nb2, rounds=40); band = (xc2[:, 0] > 40) & (xc2[:, 0] < 40 + W)
        rec = [float(r["labels"][band].mean()) for r in Rr]; full = next((i + 1 for i, v in enumerate(rec) if v > 0.99), None)
        res[f"slope{slope}_band{W}m"] = dict(rounds_to_99pct=full, metres_per_round=(W / full if full else None), recall_r1=rec[0], recall_r5=rec[4])
out["band_regrowth"] = res; out["cutoff_over_slope_m_per_round"] = {str(s): round(cutoffs()[1] / s, 2) for s in (0.3, 0.6)}
json.dump(out, open("experiments/steep_slope/diag3.json", "w"), indent=1); print(json.dumps(out, indent=1))
