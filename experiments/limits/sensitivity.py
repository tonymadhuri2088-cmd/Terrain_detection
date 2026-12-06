"""Characterise (not modify) the production algorithm: sensitivity to point density and tile size on synthetic scenes with known truth.
Usage: PYTHONPATH=. python experiments/limits/sensitivity.py density|size|steep   (seeds 200-204, production Config, PMF = rounds 0)
Writes experiments/limits/results/sensitivity_<part>.csv"""
import sys, time, numpy as np, pandas as pd
from synth import make_scene
from pipeline import classify, Config
SEEDS = range(200, 205); OUT = "experiments/limits/results/"

def metrics(pred, truth):
    return dict(type1=100 * (truth & ~pred).sum() / truth.sum(), type2=100 * (~truth & pred).sum() / max((~truth).sum(), 1),
                f1=2 * (pred & truth).sum() / (pred.sum() + truth.sum()))

def steep(slope, size, density, seed):
    rng = np.random.default_rng(seed); n = int(density * size ** 2); x, y = rng.uniform(0, size, (2, n)); z = slope * x + rng.normal(0, .03, n)
    return np.c_[x, y, z], np.ones(n, bool)

def run(part):
    rows = []
    if part == "density": cases = [("city", 200, d, None) for d in (0.25, 0.5, 1, 2, 4, 8)]
    elif part == "size": cases = [("city", s, 2.0, None) for s in (50, 100, 200, 400)]
    else: cases = [("steep0.45", 60, d, 0.45) for d in (0.25, 0.5, 1, 2, 4, 8)] + [("steep0.45", s, 2.0, 0.45) for s in (30, 60, 120, 240)]
    for kind, size, dens, sl in cases:
        for seed in SEEDS:
            xyz, truth = make_scene(size, dens, seed) if sl is None else steep(sl, size, dens, seed)
            for name, cfg in (("PMF", Config(rounds=0)), ("agent", Config())):
                t = time.perf_counter(); g, _ = classify(xyz, cfg); rows.append(dict(kind=kind, size=size, density=dens, seed=seed, method=name, n=len(xyz), sec=time.perf_counter() - t, **metrics(g, truth)))
    D = pd.DataFrame(rows); D.to_csv(OUT + f"sensitivity_{part}.csv", index=False)
    print(D.groupby(["kind", "size", "density", "method"])[["type1", "type2", "f1", "sec"]].mean().round(3).to_string())
if __name__ == "__main__" and not sys.argv[1].startswith("isprs"): run(sys.argv[1])

def isprs(part):
    """Real data: thin the ISPRS reference samples (random subsets) or crop them to a fraction of their area; production default Config."""
    from lasio import read_txt
    from evalkit import NAMES
    rows = []
    for s in NAMES:
        xyz, ref = read_txt(f"data/reference/{s}.txt"); x0, y0 = xyz[:, :2].min(0); w, h = xyz[:, :2].max(0) - (x0, y0)
        cases = [("thin", f, sd) for f in (1.0, 0.5, 0.25, 0.125) for sd in ((0,) if f == 1.0 else (0, 1, 2))] if part == "isprs_density" else [("crop", f, 0) for f in (1.0, 0.5, 0.25, 0.125)]
        for kind, f, sd in cases:
            if kind == "thin": m = np.random.default_rng(sd).random(len(xyz)) < f
            else: a = np.sqrt(f); m = (xyz[:, 0] < x0 + a * w) & (xyz[:, 1] < y0 + a * h)       # corner crop keeping fraction f of the area
            for name, cfg in (("PMF", Config(rounds=0)), ("agent", Config())):
                try: g, _ = classify(xyz[m], cfg); rows.append(dict(sample=s, level=f, seed=sd, method=name, n=int(m.sum()), **metrics(g, ref[m])))
                except Exception as e: rows.append(dict(sample=s, level=f, seed=sd, method=name, n=int(m.sum()), error=str(e)[:60]))
    D = pd.DataFrame(rows); D.to_csv(OUT + f"sensitivity_{part}.csv", index=False)
    print(D.groupby(["level", "method"])[["type1", "type2", "f1"]].mean().round(4).to_string()); print("errors:", int(D.get("error", pd.Series(dtype=object)).notna().sum()))
if len(sys.argv) > 1 and sys.argv[1].startswith("isprs"): isprs(sys.argv[1])
