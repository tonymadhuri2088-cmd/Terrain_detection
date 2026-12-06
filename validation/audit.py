"""Independent audit of the DTM validation experiments (read-only: imports production code, never writes outside validation/results).
Usage:  PYTHONPATH=. python validation/audit.py isprs|usgs|synth
Questions answered (see validation/VALIDATION_AUDIT.md): CRS, alignment, resolution, NoData, RMSE, provenance, identical coverage."""
import sys, json, numpy as np, pandas as pd
from scipy.spatial import cKDTree, Delaunay
from dtm import build_dtm
OUT = "validation/results/"

def cell_centres(bounds, cell=1.0):
    x0, y0, x1, y1 = bounds; xs = np.arange(x0 + cell / 2, x1, cell); ys = np.arange(y0 + cell / 2, y1, cell); return np.meshgrid(xs, ys)

def hull_mask(points_xy, bounds):
    gx, gy = cell_centres(bounds); return Delaunay(points_xy).find_simplex(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape) >= 0

def diff_stats(a, r, border=5):
    d = (a - r)[border:-border, border:-border]; m = np.isfinite(d); e = d[m]
    return dict(n_cells=int(m.sum()), rmse=float(np.sqrt(np.mean(e**2))), mae=float(np.mean(np.abs(e))), median_abs=float(np.median(np.abs(e))), p95=float(np.percentile(np.abs(e), 95)), bias=float(e.mean())), m

def isprs():
    import protocols
    from dtm_eval import labels_for
    from filters import remove_outliers
    rows = []; masks_equal = []
    sel = {m: protocols.protocol(protocols.load("baseline_v1"), m, "LOSO").set_index("sample") for m in ("PMF", "agent")}
    rng = np.random.default_rng(0)
    for s in sel["PMF"].index:
        res = {}
        for m in ("PMF", "agent"):
            xyz, ref, pred = labels_for(s, json.loads(sel[m].loc[s, "cfg"])); res[m] = pred
        b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0)); rd, _ = build_dtm(xyz[ref], 1.0, b)
        stats = {}; ms = {}
        for m, pred in res.items():
            a, _ = build_dtm(xyz[pred], 1.0, b); stats[m], ms[m] = diff_stats(a, rd)
        masks_equal.append(bool((ms["PMF"] == ms["agent"]).all()))
        hm = hull_mask(xyz[ref][:, :2], b)[5:-5, 5:-5]      # cells inside the convex hull of the reference ground (others are nearest-neighbour filled)
        half = rng.random(ref.sum()) < 0.5; sub = xyz[ref][half]; hd, _ = build_dtm(sub, 1.0, b); floor, _ = diff_stats(hd, rd)
        keep = remove_outliers(xyz); lost_ref = int((ref & ~keep).sum())
        for m in ("PMF", "agent"):
            rows.append(dict(sample=s, method=m, **stats[m], hull_cell_fraction=float(hm.mean()), noise_floor_rmse_half_ref=floor["rmse"], ref_ground_removed_as_outlier=lost_ref, n_ref_ground=int(ref.sum()), area_m2=int(np.prod([b[2] - b[0], b[3] - b[1]]))))
    D = pd.DataFrame(rows); D.to_csv(OUT + "isprs_dtm_audit.csv", index=False)
    P = D.pivot(index="sample", columns="method", values="rmse")
    n = D.pivot(index="sample", columns="method", values="n_cells")
    pooled = {m: float(np.sqrt((D[D.method == m].eval("rmse**2 * n_cells")).sum() / D[D.method == m].n_cells.sum())) for m in ("PMF", "agent")}
    boot = np.array([P.sample(15, replace=True, random_state=i).mean().values for i in range(4000)])
    out = dict(masks_identical_all_samples=all(masks_equal), identical_cell_counts=bool((n.PMF == n.agent).all()), mean_of_sample_rmse=P.mean().round(3).to_dict(), median_of_sample_rmse=P.median().round(3).to_dict(),
               pooled_cell_weighted_rmse=pooled, boot_ci95_mean_rmse={"PMF": np.percentile(boot[:, 0], [2.5, 97.5]).round(3).tolist(), "agent": np.percentile(boot[:, 1], [2.5, 97.5]).round(3).tolist()},
               boot_ci95_diff=np.percentile(boot[:, 0] - boot[:, 1], [2.5, 97.5]).round(3).tolist(), agent_better_on=int((P.agent < P.PMF).sum()),
               worst3_samples_pmf=P.PMF.sort_values(ascending=False).head(3).round(2).to_dict(), mean_without_top3_pmf_samples={m: float(P.drop(P.PMF.sort_values(ascending=False).head(3).index)[m].mean()) for m in ("PMF", "agent")},
               mean_noise_floor_rmse=float(D.noise_floor_rmse_half_ref.mean()), mean_hull_cell_fraction=float(D.hull_cell_fraction.mean()), total_ref_ground_removed_as_outlier=int(D.groupby("sample").ref_ground_removed_as_outlier.first().sum()))
    json.dump(out, open(OUT + "isprs_dtm_audit.json", "w"), indent=1); print(json.dumps(out, indent=1))

def usgs():
    import laspy, rasterio
    from lasio import read_las
    from pipeline import classify, Config
    from filters import pmf, remove_outliers
    res = {}
    src = laspy.read("data/usgs/USGS_LPC_CA_NoCAL_3DEP_Supp_Funding_2018_D18_w2278n1955.laz"); crop = laspy.read("data/usgs/tile_crop.las")
    sx = np.c_[src.x, src.y, src.z]; cx = np.c_[crop.x, crop.y, crop.z]
    d, i = cKDTree(sx).query(cx); dz = cx[:, 2] - sx[i, 2]   # 3-D match: a 2-D match can hit another return at the same x,y
    res["alignment_crop_vs_source"] = dict(max_3d_offset_m=float(d.max()), crop_points_found_in_source=float((d < 0.011).mean()), max_abs_dz_m=float(np.abs(dz).max()), crop_class_matches_source=float((np.asarray(crop.classification) == np.asarray(src.classification)[i]).mean()))
    res["crs"] = dict(source=str(src.header.parse_crs().name), crop_has_crs=crop.header.parse_crs() is not None, crop_vlrs=len(crop.header.vlrs))
    xyz, ref = read_las("data/usgs/tile_crop.las")
    res["points"] = dict(n=int(len(xyz)), ref_ground=int(ref.sum()), area_m2=250 * 250, ground_density_per_m2=float(ref.sum() / 62500), all_density=float(len(xyz) / 62500))
    keep = remove_outliers(xyz); xyz, ref = xyz[keep], ref[keep]; b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0))
    res["bounds"] = [float(v) for v in b]; res["grid_shape_expected"] = [int(np.ceil(b[3] - b[1])), int(np.ceil(b[2] - b[0]))]
    rd, org = build_dtm(xyz[ref], 1.0, b)
    g_def, info = classify(xyz, Config()); g_pmf, _ = classify(xyz, Config(rounds=0))
    outs = {"PMF": g_pmf, "agent(5 rounds, production)": g_def}
    rows = []; DD = {}
    for k, g in outs.items():
        a, _ = build_dtm(xyz[g], 1.0, b); st, m = diff_stats(a, rd); rows.append(dict(method=k, **st))
        for bw in (0, 5, 10, 20):
            if bw: st2, _ = diff_stats(a, rd, border=bw); rows[-1][f"rmse_border{bw}"] = st2["rmse"]
        # block bootstrap over 25 m blocks (spatial dependence)
        d = (a - rd)[5:-5, 5:-5]; DD[k] = d; nb_ = d.shape[0] // 25; blocks = [d[i*25:(i+1)*25, j*25:(j+1)*25].ravel() for i in range(nb_) for j in range(nb_)]
        rng = np.random.default_rng(0); bs = [np.sqrt(np.mean(np.concatenate([blocks[t] for t in rng.integers(0, len(blocks), len(blocks))])**2)) for _ in range(2000)]
        rows[-1]["rmse_block_boot_ci95"] = np.percentile(bs, [2.5, 97.5]).round(3).tolist()
        rows[-1]["pred_ground_also_ref_ground"] = float((g & ref).sum() / g.sum()); rows[-1]["n_pred_ground"] = int(g.sum())
    ks = list(DD); n_ = DD[ks[0]].shape[0] // 25; rng = np.random.default_rng(1)
    bl = lambda k: [DD[k][i*25:(i+1)*25, j*25:(j+1)*25].ravel() for i in range(n_) for j in range(n_)]; B0, B1 = bl(ks[0]), bl(ks[1]); diffs = []
    for _ in range(2000):
        t = rng.integers(0, len(B0), len(B0)); diffs.append(np.sqrt(np.mean(np.concatenate([B0[q] for q in t])**2)) - np.sqrt(np.mean(np.concatenate([B1[q] for q in t])**2)))
    res["paired_block_bootstrap_rmse_diff_PMF_minus_agent_ci95"] = np.percentile(diffs, [2.5, 97.5]).round(4).tolist()
    hm = hull_mask(xyz[ref][:, :2], b); res["ref_dtm_cells_outside_ref_ground_hull"] = float(1 - hm.mean())
    half = np.random.default_rng(0).random(ref.sum()) < 0.5; hd, _ = build_dtm(xyz[ref][half], 1.0, b); res["noise_floor_rmse_ref_half_vs_ref_full"] = diff_stats(hd, rd)[0]["rmse"]
    res["methods"] = rows
    # alignment/convention test: sample our DTM raster at the ground points. Correct alignment -> small residuals; shifted by 1 m -> larger
    a, _ = build_dtm(xyz[g_def], 1.0, b); H, W = a.shape; pg = xyz[g_def]
    def sample(dx, dy):
        c = np.floor((pg[:, 0] + dx - b[0])).astype(int); r = np.floor((pg[:, 1] + dy - b[1])).astype(int); ok = (c >= 0) & (c < W) & (r >= 0) & (r < H); return float(np.sqrt(np.mean((a[r[ok], c[ok]] - pg[ok, 2])**2)))
    res["alignment_rmse_at_ground_points"] = dict(correct=sample(0, 0), shifted_plus1m_x=sample(1, 0), shifted_plus1m_y=sample(0, 1), shifted_plus5m_x=sample(5, 0))
    # GeoTIFF as written by production CLI (see Task 6): checked there. Here: stored legacy outputs
    legacy = {}
    for p in ("results/final/usgs_tile/dtm.tif",):
        with rasterio.open(p) as s: arr = s.read(1); legacy[p] = dict(crs=str(s.crs), nodata=s.nodata, res=s.res, shape=s.shape, bounds=tuple(s.bounds), nan=int(np.isnan(arr).sum()))
    res["legacy_geotiff"] = legacy
    json.dump(res, open(OUT + "usgs_audit.json", "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str))

def synth():
    from experiments.steep_slope import scenes
    from pipeline import classify, Config
    from filters import remove_outliers
    rows = []
    for seed in range(200, 205):
        sc = scenes.get("G_city", seed); xyz, tr, tf = sc["xyz"], sc["truth"], sc["tfun"]; b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0)); gx, gy = cell_centres(b); T = tf(gx, gy)
        rd, _ = build_dtm(xyz[tr], 1.0, b)
        for k, cfg in (("PMF", Config(rounds=0)), ("agent", Config())):
            g, _ = classify(xyz, cfg); a, _ = build_dtm(xyz[g], 1.0, b)
            st_abs, _ = diff_stats(a, T); st_ref, _ = diff_stats(a, rd); st_lab, _ = diff_stats(rd, T)
            rows.append(dict(seed=seed, method=k, rmse_vs_TRUE_terrain=st_abs["rmse"], rmse_vs_label_DTM=st_ref["rmse"], label_DTM_rmse_vs_TRUE=st_lab["rmse"], bias_vs_true=st_abs["bias"]))
    D = pd.DataFrame(rows); D.to_csv(OUT + "synthetic_absolute.csv", index=False); print(D.groupby("method").mean(numeric_only=True).round(3).to_string())

if __name__ == "__main__": {"isprs": isprs, "usgs": usgs, "synth": synth}[sys.argv[1]]()
