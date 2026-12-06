"""E5: rounds needed for convergence. tol = label-change fraction < 1e-4 between consecutive rounds (max 60); also rounds until the ground fraction is within 0.001 of its final value."""
import numpy as np, pandas as pd, json
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from filters import remove_outliers, pmf
from lasio import read_txt, read_las
from evalkit import NAMES
from experiments.steep_slope import scenes
from experiments.steep_slope.variants import refine_x
def run(args):
    kind, name, seed = args
    if kind == "isprs": xyz, _ = read_txt(f"data/reference/{name}.txt")
    elif kind == "usgs": xyz, _ = read_las("data/usgs/tile_crop.las")
    else: xyz = scenes.get(name, seed)["xyz"]
    xc = xyz[remove_outliers(xyz)]; g0 = pmf(xc)[0]; _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); inf = {}
    refine_x(xc, g0, nb, converge=True, info=inf); h = inf["hist"]; fr = np.array([a for a, _ in h]); fin = fr[-1]
    near = int(np.argmax(np.abs(fr - fin) < 1e-3)) + 1
    return dict(kind=kind, name=name, seed=seed, rounds_tol1e4=inf["rounds_used"], rounds_within_0p001=near, hit_cap=inf["rounds_used"] >= 60)
tasks = [("steep", n, s) for n in scenes.STEEP for s in scenes.SEEDS] + [("isprs", n, 0) for n in NAMES] + [("usgs", "tile_crop", 0)] + [("guard", n, s) for n in ("G_bigbld_low", "G_bigbld_tall", "G_city") for s in scenes.SEEDS[:3]]
with ProcessPoolExecutor(4) as ex: R = pd.DataFrame(list(ex.map(run, tasks, chunksize=1)))
R.to_csv("experiments/steep_slope/results/e5_convergence.csv", index=False)
print(R[R.kind == "steep"].groupby("name")[["rounds_tol1e4", "rounds_within_0p001"]].agg(["mean", "max"]).round(1).to_string())
print(R[R.kind == "isprs"][["name", "rounds_tol1e4", "rounds_within_0p001"]].to_string(index=False)); print(R[R.kind.isin(["usgs", "guard"])].groupby(["kind", "name"])[["rounds_tol1e4", "rounds_within_0p001"]].mean().to_string())
print("cap hit:", int(R.hit_cap.sum()), "of", len(R)); print("ISPRS max rounds:", R[R.kind=='isprs'].rounds_tol1e4.max(), " median:", R[R.kind=='isprs'].rounds_tol1e4.median())
