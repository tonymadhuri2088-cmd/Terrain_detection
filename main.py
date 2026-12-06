"""Ground classification + DTM from airborne LiDAR.

    python main.py input.las --out output/            # LAS/LAZ or ISPRS .txt; omit input for the synthetic demo
    python main.py input.las --out output/ --config my.json --compare

Outputs (in --out): classified.las, dtm.tif (GeoTIFF, nodata + CRS when the input has one), result.png, report.json, run.log.
Exit codes: 0 ok, 2 bad input/config, 1 unexpected error."""
import argparse, json, logging, os, sys, time, platform
from dataclasses import asdict, fields
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lasio import read_las_full, read_txt, write_las, validate_las, InputError
from pipeline import Config, classify
from dtm import build_dtm, save_geotiff, validate_geotiff
from evaluate import metrics

log = logging.getLogger("lidar_dtm")


def parse():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", help=".las/.laz or ISPRS .txt (X Y Z label). Omit for the synthetic demo")
    ap.add_argument("--out", default="output", help="output folder (created if missing)")
    ap.add_argument("--config", help="JSON file with any Config fields (command-line flags override it)")
    ap.add_argument("--crs", help="CRS for the GeoTIFF when the input has none, e.g. EPSG:26910")
    ap.add_argument("--seed", type=int, default=0, help="seed for the synthetic demo")
    ap.add_argument("--compare", action="store_true", help="also run PMF-only and the slope filter for comparison (slow on big inputs)")
    ap.add_argument("-v", "--verbose", action="store_true")
    d = Config()
    for f in fields(Config):
        flag = "--" + f.name.replace("_", "-")
        if f.type is bool: ap.add_argument(flag, action="store_true", default=None, help=f"default {getattr(d, f.name)}")
        else: ap.add_argument(flag, type=f.type, default=None, help=f"default {getattr(d, f.name)}")
    return ap.parse_args()


def build_config(args):
    vals = {}
    if args.config:
        try: vals = json.load(open(args.config))
        except Exception as e: raise InputError(f"cannot read config '{args.config}': {e}") from e
        unknown = set(vals) - {f.name for f in fields(Config)}
        if unknown: raise InputError(f"unknown config keys: {sorted(unknown)}")
    for f in fields(Config):
        v = getattr(args, f.name)
        if v is not None: vals[f.name] = v
    return Config(**vals).validate()


def main():
    args = parse()
    os.makedirs(args.out, exist_ok=True)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(os.path.join(args.out, "run.log"), mode="w")])
    cfg = build_config(args)
    crs_wkt, synthetic = None, False
    if args.path:
        if not os.path.isfile(args.path): raise InputError(f"input file not found: {args.path}")
        if args.path.lower().endswith(".txt"): xyz, ref = read_txt(args.path)
        else:
            d = read_las_full(args.path); xyz, ref, crs_wkt = d["xyz"], d["ref"], d["crs_wkt"]
            if d["n_noise_dropped"]: log.info("dropped %d points flagged as noise/withheld", d["n_noise_dropped"])
    else:
        from synth import make_scene, true_terrain
        np.random.seed(args.seed); xyz, ref = make_scene(); synthetic = True
    log.info("%s points loaded%s", f"{len(xyz):,}", " (synthetic demo)" if synthetic else "")
    if ref is None: log.info("no reference ground labels in input: accuracy will not be reported")
    crs = args.crs or crs_wkt
    if not crs and not synthetic: log.warning("no CRS in input and none given (--crs): GeoTIFF will be written without georeferencing")

    ground, info = classify(xyz, cfg)
    report = dict(input=args.path or "synthetic", n_points=int(len(xyz)), info=info,
                  environment=dict(python=platform.python_version(), numpy=np.__version__))
    if ref is not None:
        m = metrics(ground, ref); report["metrics"] = {k: float(v) for k, v in m.items()}
        log.info("precision %.4f  recall %.4f  F1 %.4f", m["precision"], m["recall"], m["f1"])

    gx = xyz[ground]; bounds = (*xyz[:, :2][np.isfinite(xyz[:, :2]).all(1)].min(0), *xyz[:, :2][np.isfinite(xyz[:, :2]).all(1)].max(0))
    dtm, origin, dinfo = build_dtm(gx, cfg.cell, bounds, return_info=True)
    tif = os.path.join(args.out, "dtm.tif"); save_geotiff(tif, dtm, origin, crs=crs, tags=dict(method=dinfo["method"]))
    report["dtm"] = validate_geotiff(tif, expected_shape=dtm.shape, expected_cell=cfg.cell, expect_crs=bool(crs)); report["dtm"]["interpolation"] = dinfo["method"]
    las = os.path.join(args.out, "classified.las"); sc = write_las(las, xyz, ground, crs_wkt=crs if crs and str(crs).startswith(("PROJCS", "GEOGCS", "COMPD")) else crs_wkt)
    report["las"] = validate_las(las, xyz, ground, sc)
    if synthetic:
        gxx, gyy = np.meshgrid(np.arange(origin[0] + cfg.cell / 2, bounds[2], cfg.cell), np.arange(origin[1] + cfg.cell / 2, bounds[3], cfg.cell))
        e = (dtm - true_terrain(gxx, gyy))[5:-5, 5:-5]; report["dtm_rmse_vs_truth_m"] = float(np.sqrt(np.mean(e ** 2))); log.info("DTM RMSE vs true terrain: %.3f m", report["dtm_rmse_vs_truth_m"])
    if args.compare:
        from filters import pmf, slope_filter
        ok = np.isfinite(xyz).all(1); p = pmf(xyz[ok], cell=cfg.cell, max_window=cfg.max_window, slope=cfg.pmf_slope)[0]; s = slope_filter(xyz[ok])
        cmp = {}
        for nm, g in (("PMF", p), ("Slope", s)):
            full = np.zeros(len(xyz), bool); full[np.where(ok)[0][g]] = True
            if ref is not None: cmp[nm] = {k: float(v) for k, v in metrics(full, ref).items()}
        report["comparison"] = cmp; log.info("comparison: %s", cmp)

    fig, ax = plt.subplots(1, 3, figsize=(17, 5))
    s_ = ax[0].scatter(xyz[:, 0], xyz[:, 1], c=xyz[:, 2], s=1, cmap="terrain"); ax[0].set_title("Raw points (colour = elevation)"); plt.colorbar(s_, ax=ax[0])
    ax[1].scatter(xyz[~ground, 0], xyz[~ground, 1], s=1, c="green", label="non-ground"); ax[1].scatter(gx[:, 0], gx[:, 1], s=1, c="saddlebrown", label="ground"); ax[1].legend(markerscale=8); ax[1].set_title("Classification")
    im = ax[2].imshow(dtm, origin="lower", cmap="terrain", extent=[bounds[0], bounds[2], bounds[1], bounds[3]]); ax[2].set_title(f"DTM ({cfg.cell:g} m)"); plt.colorbar(im, ax=ax[2])
    plt.tight_layout(); plt.savefig(os.path.join(args.out, "result.png"), dpi=110); plt.close(fig)
    json.dump(report, open(os.path.join(args.out, "report.json"), "w"), indent=2, default=str)
    log.info("saved classified.las, dtm.tif, result.png, report.json in %s", args.out)


if __name__ == "__main__":
    try: main()
    except InputError as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(2)
    except Exception as e:
        logging.getLogger("lidar_dtm").exception("unexpected failure"); print(f"unexpected error: {type(e).__name__}: {e}", file=sys.stderr); sys.exit(1)
