"""Runtime / peak-memory benchmark of each pipeline stage. Usage: python bench.py <dataset> [out.json]
dataset: samp11 | samp12 | usgs | synth<size> (e.g. synth400 = 400 m x 400 m, 2 pts/m2)"""
import sys, time, json, resource, numpy as np
from lasio import read_txt, read_las
from synth import make_scene
from filters import remove_outliers, pmf, slope_filter, icm_refine
from dtm import build_dtm
name = sys.argv[1]
if name.startswith("samp"): xyz, _ = read_txt(f"data/reference/{name}.txt")
elif name == "usgs": xyz, _ = read_las("data/usgs/tile_crop.las")
else: xyz, _ = make_scene(size=int(name[5:]), density=2.0, seed=1)
t = {}; rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
def stage(k, f):
    t0 = time.perf_counter(); r = f(); t[k] = round(time.perf_counter() - t0, 3); t[k + "_peakMB"] = round(rss()); return r
keep = stage("outliers", lambda: remove_outliers(xyz)); xc = xyz[keep]
g, terr = stage("pmf", lambda: pmf(xc))
stage("slope", lambda: slope_filter(xc))
m = stage("icm5", lambda: icm_refine(xc, g, terr, sigma=0.2, beta=0.1, rounds=5))
stage("dtm", lambda: build_dtm(xc[m], 1.0))
t.update(dataset=name, n_points=int(len(xyz)), total_agent=round(t["outliers"] + t["pmf"] + t["icm5"], 3))
print(json.dumps(t)); 
if len(sys.argv) > 2: open(sys.argv[2], "a").write(json.dumps(t) + "\n")
