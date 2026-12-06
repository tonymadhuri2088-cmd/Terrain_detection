"""python -m experiments.steep_slope.bench_var <variant> <samp11|samp53|usgs|steep200>  -> one JSON line (fresh process: peak RSS is for this run alone)"""
import sys, time, json, resource, numpy as np
from lasio import read_txt, read_las
from experiments.steep_slope.variants import classify_x
from experiments.steep_slope import scenes
v, ds = sys.argv[1], sys.argv[2]
if ds.startswith("samp"): xyz, ref = read_txt(f"data/reference/{ds}.txt")
elif ds == "usgs": xyz, ref = read_las("data/usgs/tile_crop.las")
else: sc = scenes.get("steep_s0.6_t200", 100); xyz, ref = sc["xyz"], sc["truth"]
base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
ts = []
for _ in range(3): t0 = time.perf_counter(); pred, _ = classify_x(xyz, v); ts.append(time.perf_counter() - t0)
tp = (pred & ref).sum(); fp = (pred & ~ref).sum(); fn = (~pred & ref).sum(); tn = (~pred & ~ref).sum()
p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
print(json.dumps(dict(variant=v, dataset=ds, n=len(xyz), sec_median=round(float(np.median(ts)), 3), peak_rss_MB=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), baseline_rss_MB=round(base),
  precision=round(float(p), 4), recall=round(float(r), 4), f1=round(float(2 * p * r / max(p + r, 1e-9)), 4), type1=round(float(fn / max(tp + fn, 1)), 4), type2=round(float(fp / max(fp + tn, 1)), 4) if (fp + tn) else None)))
