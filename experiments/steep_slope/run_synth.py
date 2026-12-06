"""python -m experiments.steep_slope.run_synth <variant> [steep|guards|all]  -> results/synth_<variant>.csv (appends per group)"""
import sys, os, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from experiments.steep_slope import scenes
from experiments.steep_slope.variants import classify_x

def metrics(pred, truth):
    tp = int((pred & truth).sum()); fp = int((pred & ~truth).sum()); fn = int((~pred & truth).sum()); tn = int((~pred & ~truth).sum())
    p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
    return dict(precision=p, recall=r, f1=2 * p * r / max(p + r, 1e-9), type1=fn / max(tp + fn, 1), type2=(fp / (fp + tn)) if (fp + tn) else np.nan, fp=fp, fn=fn)

def one(args):
    variant, name, seed = args; sc = scenes.get(name, seed); xyz, truth = sc["xyz"], sc["truth"]; info = {}
    t0 = time.perf_counter(); pred, terr = classify_x(xyz, variant, info=info); sec = time.perf_counter() - t0
    row = dict(variant=variant, scene=name, seed=seed, n=len(xyz), sec=sec, rounds=info.get("rounds_used"), stop=info.get("stop"), **metrics(pred, truth))
    gm = truth & np.isfinite(terr)
    if sc["tfun"] is not None and gm.any():
        e = terr[gm] - sc["tfun"](xyz[gm, 0], xyz[gm, 1]); row.update(terr_bias=float(e.mean()), terr_rmse=float(np.sqrt((e ** 2).mean())))
    for k, m in sc["masks"].items():
        mt = m & truth                                     # ground-truth ground inside the mask -> recall; non-ground inside -> leakage
        if mt.any(): row[f"recall_{k}"] = float(pred[mt].mean())
        mn = m & ~truth
        if mn.any(): row[f"leak_{k}"] = float(pred[mn].mean())
    return row

if __name__ == "__main__":
    variant = sys.argv[1]; grp = sys.argv[2] if len(sys.argv) > 2 else "all"
    names = (scenes.STEEP if grp in ("steep", "all") else []) + (scenes.GUARDS if grp in ("guards", "all") else [])
    tasks = [(variant, n, s) for n in names for s in scenes.SEEDS]
    t0 = time.time()
    with ProcessPoolExecutor(4) as ex: rows = list(ex.map(one, tasks, chunksize=1))
    sfx = "" if scenes.SEED0 == 100 else f"_s{scenes.SEED0}"; f = f"experiments/steep_slope/results/synth_{variant}_{grp}{sfx}.csv"; pd.DataFrame(rows).to_csv(f, index=False); print(variant, grp, len(rows), "runs", f"{time.time()-t0:.0f}s")
