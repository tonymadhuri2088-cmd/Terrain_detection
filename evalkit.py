"""Scoring engine: runs a grid of configurations on the 15 ISPRS samples (in parallel) and records, for every
(sample, configuration), the confusion counts and metrics. Nothing here selects a configuration; selection and
protocol logic is in protocols.py, so that the same code judges every experiment.
Scoring convention (same as the baseline): metrics over ALL labelled points; points removed as outliers count as
predicted non-ground."""
import glob, itertools, json, os, sys, time
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf
from agent import refine

DATA = "data/reference"
NAMES = [os.path.basename(p)[:-4] for p in sorted(glob.glob(f"{DATA}/samp*.txt"))]
PMF_GRID = [(1.0, w, s) for w in (20.0, 33.0) for s in (0.15, 0.3)]      # cell, window, slope (same 4 as the baseline study)
SIGMAS, BETAS, ROUNDS = (0.15, 0.2, 0.3), (0.0, 0.1), (1, 3, 5)
DEFAULT = dict(pmf=(1.0, 33.0, 0.15), sigma=0.2, beta=0.1, rounds=5)       # shipped default of the baseline

def site(name):                       # ISPRS naming: first digit of the sample number = site
    return name[4]

def make_grid(**opts):
    cfgs = [dict(pmf=p, rounds=0) for p in PMF_GRID]                                   # plain PMF
    cfgs += [dict(pmf=p, sigma=s, beta=b, rounds=r, **opts) for p, s, b, r in itertools.product(PMF_GRID, SIGMAS, BETAS, ROUNDS)]
    return cfgs

def cid(c):
    return json.dumps(c, sort_keys=True)

def _counts(pred, true):
    tp = int((pred & true).sum()); fp = int((pred & ~true).sum()); fn = int((~pred & true).sum()); tn = int((~pred & ~true).sum())
    return tp, fp, fn, tn

def _work(args):
    name, cfgs = args
    xyz, ref = read_txt(f"{DATA}/{name}.txt"); keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
    cache, rows = {}, []
    for c in cfgs:
        t0 = time.perf_counter()
        if c["pmf"] not in cache:
            cell, win, sl = c["pmf"]; cache[c["pmf"]] = pmf(xc, cell=cell, max_window=win, slope=sl)[0]
        g = cache[c["pmf"]]
        if c["rounds"] > 0:
            opts = {k: v for k, v in c.items() if k not in ("pmf", "sigma", "beta", "rounds")}
            g = refine(xc, g, nb, sigma=c["sigma"], beta=c["beta"], rounds=c["rounds"], **opts)
        full = np.zeros(len(xyz), bool); full[idx[g]] = True
        tp, fp, fn, tn = _counts(full, ref)
        p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
        rows.append(dict(sample=name, cfg=cid(c), tp=tp, fp=fp, fn=fn, tn=tn, precision=p, recall=r, f1=2 * p * r / max(p + r, 1e-9),
                         type1=fn / max(tp + fn, 1), type2=fp / max(fp + tn, 1), total=(fp + fn) / len(xyz), sec=time.perf_counter() - t0))
    return rows

def run_grid(cfgs, out_csv, workers=4):
    from guard import check_writable; check_writable(out_csv)          # never overwrite the archived baseline results
    with ProcessPoolExecutor(workers) as ex:
        rows = [r for part in ex.map(_work, [(n, cfgs) for n in NAMES]) for r in part]
    pd.DataFrame(rows).to_csv(out_csv, index=False); return out_csv

if __name__ == "__main__":
    run_id = sys.argv[1]; opts = {}
    for a in sys.argv[2:]:
        k, v = a.split("="); opts[k] = {"True": True, "False": False}.get(v, float(v) if v.replace(".", "").replace("-", "").isdigit() else v)
    from guard import check_writable; check_writable(f"runs/{run_id}/config.json")
    os.makedirs(f"runs/{run_id}", exist_ok=True)
    json.dump(dict(run_id=run_id, options=opts, default=DEFAULT, grid=dict(pmf=PMF_GRID, sigma=SIGMAS, beta=BETAS, rounds=ROUNDS),
                   started=time.strftime("%Y-%m-%d %H:%M:%S")), open(f"runs/{run_id}/config.json", "w"), indent=1)
    t0 = time.time(); run_grid(make_grid(**opts), f"runs/{run_id}/grid.csv"); print(run_id, f"done in {time.time()-t0:.0f}s")
