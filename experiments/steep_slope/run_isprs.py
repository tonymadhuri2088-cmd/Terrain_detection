"""python -m experiments.steep_slope.run_isprs <variant> [part parts]  -> runs/steep_<variant>/grid.csv   (evalkit grid + protocols.py unchanged)"""
import sys, os, json, time, multiprocessing as mp, pandas as pd
mp.set_start_method("fork", force=True)
import evalkit
from experiments.steep_slope.variants import VARIANTS, refine_x, pmf_x
variant = sys.argv[1]; part, parts = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
pk, rk = VARIANTS[variant]
if variant == "E6":
    from experiments.steep_slope.e6 import refine_e6
    evalkit.refine = lambda xyz, init, nb, sigma=0.2, beta=0.1, rounds=5, **o: refine_e6(xyz, init, nb, base_rounds=rounds, sigma=sigma, beta=beta)
else: evalkit.refine = refine_x
evalkit.pmf = lambda xc, cell=1.0, max_window=33.0, slope=0.15: pmf_x(xc, cell=cell, max_window=max_window, slope=slope, **pk)
evalkit.NAMES = evalkit.NAMES[part::parts]
out = f"runs/steep_{variant}"; os.makedirs(out, exist_ok=True)
json.dump(dict(run_id=f"steep_{variant}", variant=variant, pmf_opts=pk, refine_opts=rk, default=evalkit.DEFAULT), open(f"{out}/config.json", "w"), indent=1)
t0 = time.time(); evalkit.run_grid(evalkit.make_grid(**rk), f"{out}/grid_part{part}.csv"); print(variant, f"part {part}/{parts}", f"{time.time()-t0:.0f}s")
