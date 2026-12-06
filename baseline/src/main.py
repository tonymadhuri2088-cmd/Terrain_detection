"""Run the full pipeline: load -> denoise -> filter (3 methods) -> DTM -> evaluate -> plots.
Usage: python main.py                # synthetic demo
       python main.py file.las       # real LiDAR (uses existing class-2 labels as reference if present)"""
import argparse, os, time, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from synth import make_scene, true_terrain
from lasio import read_las, read_txt, write_las
from filters import remove_outliers, pmf, slope_filter, icm_refine
from dtm import build_dtm, save_geotiff
from evaluate import metrics

ap = argparse.ArgumentParser()
ap.add_argument("path", nargs="?", help=".las/.laz, or ISPRS .txt reference file (X Y Z 0/1). Omit for synthetic demo")
ap.add_argument("--out", default=".", help="folder for dtm.tif, classified.las, result.png")
ap.add_argument("--cell", type=float, default=1.0, help="DTM / filter grid size in metres")
ap.add_argument("--slope", type=float, default=0.15, help="PMF terrain slope parameter")
ap.add_argument("--max-slope", type=float, default=0.35, help="slope-filter maximum terrain slope (rise/run)")
ap.add_argument("--radius", type=float, default=6.0, help="slope-filter search radius (m)")
ap.add_argument("--sigma", type=float, default=0.2, help="MRF: allowed spread (m) of ground around the estimated terrain")
ap.add_argument("--beta", type=float, default=0.1, help="MRF: neighbour-agreement strength (0 = ignore neighbours)")
ap.add_argument("--rounds", type=int, default=5, help="MRF: number of terrain re-estimation rounds")
ap.add_argument("--max-window", type=float, default=33.0, help="PMF largest window (m); > biggest building")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
CELL = args.cell
if args.path:
    xyz, ref = (read_txt if args.path.lower().endswith(".txt") else read_las)(args.path); synthetic = False
else:
    xyz, ref = make_scene(); synthetic = True
print(f"{len(xyz):,} points loaded")

keep = remove_outliers(xyz)
xyz_c, ref_c = xyz[keep], (ref[keep] if ref is not None else None)
print(f"outliers removed: {(~keep).sum()}")

results, t = {}, {}
t0 = time.time(); g_pmf, terr = pmf(xyz_c, cell=CELL, max_window=args.max_window, slope=args.slope); t["PMF"] = time.time() - t0
results["PMF"] = g_pmf
t0 = time.time(); results["Slope"] = slope_filter(xyz_c, radius=args.radius, max_slope=args.max_slope); t["Slope"] = time.time() - t0
t0 = time.time(); results["PMF+MRF(ICM)"] = icm_refine(xyz_c, g_pmf, terr, sigma=args.sigma, beta=args.beta, rounds=args.rounds); t["PMF+MRF(ICM)"] = time.time() - t0 + t["PMF"]

print(f"\n{'method':<14}{'prec':>7}{'recall':>8}{'F1':>7}{'time(s)':>9}" + ("   DTM RMSE(m)" if synthetic else ""))
bounds = (*xyz_c[:, :2].min(0), *xyz_c[:, :2].max(0))
dtms = {}
for name, g in results.items():
    dtm, origin = build_dtm(xyz_c[g], CELL, bounds); dtms[name] = (dtm, origin)
    row = f"{name:<14}"
    if ref_c is not None:
        full = np.zeros(len(xyz), bool); full[np.where(keep)[0][g]] = True; m = metrics(full, ref); row += f"{m['precision']:>7.3f}{m['recall']:>8.3f}{m['f1']:>7.3f}"
    row += f"{t[name]:>9.2f}"
    if synthetic:
        gx, gy = np.meshgrid(np.arange(origin[0] + CELL / 2, bounds[2], CELL), np.arange(origin[1] + CELL / 2, bounds[3], CELL))
        inner = (slice(5, -5), slice(5, -5))      # ignore 5 m border (extrapolation)
        row += f"   {np.sqrt(np.mean((dtm - true_terrain(gx, gy))[inner] ** 2)):.3f}"
    print(row)

best = "PMF+MRF(ICM)"
dtm, origin = dtms[best]
save_geotiff(os.path.join(args.out, "dtm.tif"), dtm, origin)
write_las(os.path.join(args.out, "classified.las"), xyz_c, results[best])

fig, ax = plt.subplots(1, 3, figsize=(17, 5))
s = ax[0].scatter(xyz_c[:, 0], xyz_c[:, 1], c=xyz_c[:, 2], s=1, cmap="terrain"); ax[0].set_title("Raw points (colour = elevation)"); plt.colorbar(s, ax=ax[0])
g = results[best]; ax[1].scatter(xyz_c[~g, 0], xyz_c[~g, 1], s=1, c="green", label="non-ground"); ax[1].scatter(xyz_c[g, 0], xyz_c[g, 1], s=1, c="saddlebrown", label="ground"); ax[1].legend(markerscale=8); ax[1].set_title(f"Classification ({best})")
im = ax[2].imshow(dtm, origin="lower", cmap="terrain", extent=[bounds[0], bounds[2], bounds[1], bounds[3]]); ax[2].set_title("DTM (1 m)"); plt.colorbar(im, ax=ax[2])
plt.tight_layout(); plt.savefig(os.path.join(args.out, "result.png"), dpi=110)
print("\nsaved: dtm.tif, classified.las, result.png")
