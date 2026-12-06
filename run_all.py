"""Run every ISPRS reference sample with (a) default settings and (b) a small grid search,
then write results/summary.md, results/summary.csv, results/f1_chart.png.
Scoring covers EVERY labelled point: points removed as outliers count as predicted non-ground."""
import glob, itertools, os, time, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lasio import read_txt
from filters import remove_outliers, pmf, slope_filter, icm_refine
from evaluate import metrics

FILES = sorted(glob.glob("data/reference/samp*.txt"))
DEFAULT = dict(cell=1.5, max_window=33.0, slope=0.2, max_slope=0.35)

def load(path):
    xyz, ref = read_txt(path); keep = remove_outliers(xyz)
    return xyz, ref, keep

def expand(g, keep):
    full = np.zeros(len(keep), bool); full[np.where(keep)[0][g]] = True; return full

def run_pmf_mrf(xyz_c, cell, max_window, slope):
    g, terr = pmf(xyz_c, cell=cell, max_window=max_window, slope=slope)
    return g, icm_refine(xyz_c, g, terr)

data = {os.path.basename(f)[:-4]: load(f) for f in FILES}
print(len(data), "samples loaded:", ", ".join(data))

_slope_cache = {}
def slope_cached(name, xyz_c, ms):
    if (name, ms) not in _slope_cache:
        _slope_cache[(name, ms)] = slope_filter(xyz_c, max_slope=ms)
    return _slope_cache[(name, ms)]

def score(g, ref, keep):
    m = metrics(expand(g, keep), ref)
    return m

# ---- (a) default settings, all methods ----
rows = []
for name, (xyz, ref, keep) in data.items():
    xyz_c = xyz[keep]
    t0 = time.time(); g_p, g_m = run_pmf_mrf(xyz_c, DEFAULT["cell"], DEFAULT["max_window"], DEFAULT["slope"]); tp = time.time() - t0
    g_s = slope_cached(name, xyz_c, DEFAULT["max_slope"])
    for meth, g in (("PMF", g_p), ("Slope", g_s), ("PMF+MRF", g_m)):
        m = score(g, ref, keep); rows.append((name, "default", meth, len(xyz), m["precision"], m["recall"], m["f1"], m["type1"], m["type2"]))
    print(name, "default done", flush=True)

# ---- (b) grid search: one global config per method, chosen by mean F1 over all samples ----
grid_pmf = list(itertools.product([1.0, 1.5, 2.0], [20.0, 33.0, 50.0], [0.15, 0.3]))   # cell, max_window, slope
best = {}
cache_pm = {}
for cfg in grid_pmf:
    f1p, f1m = [], []
    for name, (xyz, ref, keep) in data.items():
        g_p, g_m = run_pmf_mrf(xyz[keep], *cfg)
        f1p.append(score(g_p, ref, keep)["f1"]); f1m.append(score(g_m, ref, keep)["f1"])
    cache_pm[cfg] = (np.mean(f1p), np.mean(f1m))
best["PMF"] = max(cache_pm, key=lambda c: cache_pm[c][0]); best["PMF+MRF"] = max(cache_pm, key=lambda c: cache_pm[c][1])
print("best PMF cfg (cell,window,slope):", best["PMF"], "mean F1 %.3f" % cache_pm[best["PMF"]][0])
print("best PMF+MRF cfg:", best["PMF+MRF"], "mean F1 %.3f" % cache_pm[best["PMF+MRF"]][1], flush=True)

slope_f1 = {}
for ms in (0.35, 0.7, 1.0):
    slope_f1[ms] = np.mean([score(slope_cached(n, xyz[keep], ms), ref, keep)["f1"] for n, (xyz, ref, keep) in data.items()])
    print("slope filter max_slope", ms, "mean F1 %.3f" % slope_f1[ms], flush=True)
best_ms = max(slope_f1, key=slope_f1.get)

for name, (xyz, ref, keep) in data.items():
    xyz_c = xyz[keep]
    g_p, _ = run_pmf_mrf(xyz_c, *best["PMF"]); _, g_m = run_pmf_mrf(xyz_c, *best["PMF+MRF"])
    g_s = slope_cached(name, xyz_c, best_ms)
    for meth, g in (("PMF", g_p), ("Slope", g_s), ("PMF+MRF", g_m)):
        m = score(g, ref, keep); rows.append((name, "tuned", meth, len(xyz), m["precision"], m["recall"], m["f1"], m["type1"], m["type2"]))

# ---- write outputs ----
os.makedirs("results", exist_ok=True)
import csv
with open("results/summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["sample", "settings", "method", "points", "precision", "recall", "f1", "type1_err", "type2_err"]); w.writerows(rows)

def table(setting):
    meths = ["PMF", "Slope", "PMF+MRF"]
    lines = [f"| Sample | Points | " + " | ".join(f"{m} F1" for m in meths) + " |", "|---|---|" + "---|" * len(meths)]
    for name in data:
        r = {m: next(x for x in rows if x[0] == name and x[1] == setting and x[2] == m) for m in meths}
        lines.append(f"| {name} | {r['PMF'][3]:,} | " + " | ".join(f"{r[m][6]:.3f}" for m in meths) + " |")
    mean = {m: np.mean([x[6] for x in rows if x[1] == setting and x[2] == m]) for m in meths}
    lines.append("| **mean** | | " + " | ".join(f"**{mean[m]:.3f}**" for m in meths) + " |")
    return "\n".join(lines), mean

t_def, mean_def = table("default"); t_tun, mean_tun = table("tuned")
md = f"""# Results on all {len(data)} ISPRS reference samples (F1; every labelled point scored)

## Default settings (cell {DEFAULT['cell']} m, window {DEFAULT['max_window']} m, slope {DEFAULT['slope']}, slope-filter max_slope {DEFAULT['max_slope']})
{t_def}

## Tuned settings (one global setting per method, chosen by mean F1 on these same samples)
- PMF: cell/window/slope = {best['PMF']}
- PMF+MRF: cell/window/slope = {best['PMF+MRF']}
- Slope filter: max_slope = {best_ms}
{t_tun}

Note: tuning and scoring use the same samples, so tuned scores are optimistic; the default table is the unbiased comparison.
"""
open("results/summary.md", "w").write(md); print(md)

# chart: per-sample F1, tuned
fig, ax = plt.subplots(figsize=(13, 4.5)); names = list(data); x = np.arange(len(names)); wd = 0.27
for i, (meth, c) in enumerate((("PMF", "#7f8c8d"), ("Slope", "#c0392b"), ("PMF+MRF", "#27ae60"))):
    ax.bar(x + (i - 1) * wd, [next(r[6] for r in rows if r[0] == n and r[1] == "default" and r[2] == meth) for n in names], wd, label=meth, color=c)
ax.set_xticks(x); ax.set_xticklabels(names, rotation=45); ax.set_ylabel("F1"); ax.set_ylim(0.4, 1.02); ax.legend(); ax.set_title("Ground-filtering F1 per ISPRS sample (default settings)")
plt.tight_layout(); plt.savefig("results/f1_chart.png", dpi=110)
