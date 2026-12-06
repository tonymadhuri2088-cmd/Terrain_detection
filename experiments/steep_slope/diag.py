"""Diagnostics for the steep-slope recall limitation. READ-ONLY with respect to production code:
imports pmf / refine / _ground_terrain and re-implements the agent loop only to record per-round state
(asserted bit-identical to agent.refine for every round)."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
from filters import remove_outliers, pmf, _grid, _min_surface
from scipy.ndimage import grey_opening
from agent import refine, _ground_terrain

SIGMA, BETA, K, ITERS = 0.2, 0.1, 8, 6

def plane(n=8000, slope=0.0, seed=0, size=60, direction="x"):
    """Exactly tests_edge.plane: XY uniform random in size x size, z = slope*x + N(0, 0.03). All points are TRUE ground."""
    r = np.random.default_rng(seed); x, y = r.uniform(0, size, (2, n))
    t = x if direction == "x" else (x + y) / np.sqrt(2)
    return np.c_[x, y, slope * t + r.normal(0, 0.03, n)], (lambda X, Y: slope * (X if direction == "x" else (X + Y) / np.sqrt(2)))

def setup(xyz):
    keep = remove_outliers(xyz); xc = xyz[keep]
    g0 = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)[0]
    _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=K + 1); return keep, xc, g0, nb[:, 1:]

def trace(xc, init, nb, sigma=SIGMA, beta=BETA, rounds=5):
    """Same maths as agent.refine, records labels / terrain / unary decision after each round."""
    labels, rec = init.copy(), []
    for r in range(rounds):
        terr, _, _ = _ground_terrain(xc, labels)
        resid = xc[:, 2] - terr
        e_g = 0.5 * (resid / sigma) ** 2 + np.log(sigma)
        e_n = -np.log(0.5 / 15.0) * np.ones_like(resid); e_n = np.where(resid > 0, e_n, e_n + 6.0)
        unary_ground = e_g <= e_n
        for _ in range(ITERS):
            fg = labels[nb].mean(1)
            new = (e_g + beta * K * (1 - fg)) <= (e_n + beta * K * fg)
            if (new == labels).all(): break
            labels = new
        rec.append(dict(labels=labels.copy(), terr=terr, resid=resid, unary=unary_ground))
    return rec

def cutoffs(sigma=SIGMA):
    r = np.linspace(-3, 3, 600001); e_g = 0.5 * (r / sigma) ** 2 + np.log(sigma)
    e_n = -np.log(0.5 / 15.0) + np.where(r > 0, 0, 6.0); ok = r[e_g <= e_n]; return float(ok.min()), float(ok.max())

if __name__ == "__main__":
    out = {}
    slope = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
    xyz, tz = plane(8000, slope, 0); keep, xc, g0, nb = setup(xyz)
    # ---- Task 1: facts
    d1 = cKDTree(xc[:, :2]).query(xc[:, :2], k=2)[0][:, 1]
    true_z = tz(xc[:, 0], xc[:, 1])
    out["facts"] = dict(slope=slope, angle_deg=float(np.degrees(np.arctan(slope))), n=len(xyz), n_after_outlier_removal=int(keep.sum()), area_m2=3600,
        density_per_m2=len(xyz) / 3600, mean_nn_spacing_m=float(d1.mean()), mean_6nn_radius_m=float(cKDTree(xc[:, :2]).query(xc[:, :2], k=7)[0][:, 6].mean()),
        z_noise_sd_m=float((xc[:, 2] - true_z).std()), z_range_m=float(np.ptp(xc[:, 2])), truth_ground_fraction=1.0, surface="planar, tilted along +x, Gaussian z-noise sd 0.03, XY uniform random")
    out["facts"]["rise_over_one_spacing_m"] = float(slope * d1.mean()); out["facts"]["cutoffs_resid_m"] = cutoffs()
    # ---- Task 1: recall after PMF and each round; verify trace == refine
    rec = trace(xc, g0, nb); recall = [float(g0.mean())] + [float(r["labels"].mean()) for r in rec]
    for r_ in (1, 3, 5): assert (refine(xc, g0, nb, rounds=r_) == rec[r_ - 1]["labels"]).all()
    out["recall_pmf_then_rounds1to5"] = recall
    # ---- H1 PMF: recall after each window; z above cell min
    ix, iy, shape = _grid(xc, 1.0); surf = _min_surface(xc, ix, iy, shape)
    windows = [3]
    while windows[-1] < 33: windows.append(2 * windows[-1] - 1 if len(windows) < 3 else windows[-1] + 4)
    ok, prev, per_w = np.ones(len(xc), bool), surf, []
    for w in windows:
        op = grey_opening(prev, size=(w, w)); dh = min(3.0, 0.3 + 0.15 * (w - 3)) if w > 3 else 0.3
        ok &= (xc[:, 2] - op[iy, ix]) <= dh; prev = op; per_w.append((w, round(dh, 2), float(ok.mean())))
    out["pmf_recall_after_window(w,dh,recall)"] = per_w
    above = xc[:, 2] - surf[iy, ix]; out["pmf_H1"] = dict(frac_points_more_than_dh0_above_own_cell_min=float((above > 0.3).mean()), mean_height_above_cell_min=float(above.mean()),
        expected_relief_per_1m_cell=slope * 1.0, pmf_recall_dh0_matched=float(pmf(xc, dh0=0.3 + slope)[0].mean()))
    # ---- H1 vs agent: oracle init (all true ground) and PMF with matched dh0 as init
    o = trace(xc, np.ones(len(xc), bool), nb); out["oracle_init_recall_rounds"] = [float(r["labels"].mean()) for r in o]
    gm = pmf(xc, dh0=0.3 + slope)[0]; m = trace(xc, gm, nb); out["matched_dh0_PMF_init_recall_rounds"] = [float(gm.mean())] + [float(r["labels"].mean()) for r in m]
    # ---- H2/H3/H4: terrain-estimate error for different label sets (true terrain known)
    def terr_err(labels, self_ex=False):
        t, _, _ = _ground_terrain(xc, labels, self_exclude=self_ex); e = t - true_z
        gi = np.where(labels)[0]; tree = cKDTree(xc[gi, :2]); _, j = tree.query(xc[:, :2], k=7 if self_ex else 6)
        return dict(bias=float(e.mean()), rms=float(np.sqrt((e ** 2).mean())), sd=float(e.std()))
    allT = np.ones(len(xc), bool)
    out["terrain_error_vs_truth"] = {"oracle labels, agent IDW (self included)": terr_err(allT), "oracle labels, self excluded": terr_err(allT, True),
        "PMF-init labels": terr_err(g0), "labels after round 1": terr_err(rec[0]["labels"]), "labels after round 5": terr_err(rec[4]["labels"])}
    # local-plane fit on the 6 nearest oracle points (diagnostic only)
    _, j = cKDTree(xc[:, :2]).query(xc[:, :2], k=7); j = j[:, 1:]; dx = xc[j, :2] - xc[:, None, :2]
    A = np.concatenate([np.ones_like(dx[..., :1]), dx], 2); c = np.linalg.lstsq if False else None
    sol = np.linalg.solve(np.swapaxes(A, 1, 2) @ A + 1e-9 * np.eye(3), np.swapaxes(A, 1, 2) @ xc[j, 2][..., None])[..., 0]
    out["local_plane_fit_oracle_terrain_rms"] = float(np.sqrt(((sol[:, 0] - true_z) ** 2).mean()))
    # NN geometry: asymmetry of the 6 ground neighbours used by the IDW (centroid offset along the slope)
    def asym(labels):
        gi = np.where(labels)[0]; tr = cKDTree(xc[gi, :2]); d, jj = tr.query(xc[:, :2], k=6); w = 1 / (d + .5) ** 2
        off = ((xc[gi, :2][jj] - xc[:, None, :2]) * w[..., None]).sum(1) / w.sum(1)[:, None]; return float(np.abs(off[:, 0]).mean()), float(off[:, 0].mean())
    out["idw_weighted_centroid_offset_along_slope(|mean|,mean)_m"] = {"oracle": asym(allT), "pmf_init": asym(g0), "round5": asym(rec[4]["labels"])}
    # ---- H5/H6: decomposition of final false negatives
    fin = rec[4]; fn = ~fin["labels"]; last = rec[4]
    out["final_FN"] = dict(n=int(fn.sum()), frac_of_points=float(fn.mean()), unary_rejects_share=float((~last["unary"][fn]).mean()),
        resid_above_cutoff_share=float((last["resid"][fn] > out["facts"]["cutoffs_resid_m"][1]).mean()), resid_below_cutoff_share=float((last["resid"][fn] < out["facts"]["cutoffs_resid_m"][0]).mean()),
        mean_resid_FN=float(last["resid"][fn].mean()), mean_resid_TP=float(last["resid"][~fn].mean()), sd_resid_TP=float(last["resid"][~fn].std()))
    # oracle terrain residual (what the Gaussian sees if the terrain were the best IDW) -> fraction outside cutoffs
    t, _, _ = _ground_terrain(xc, allT); ro = xc[:, 2] - t; lo, hi = out["facts"]["cutoffs_resid_m"]
    out["gaussian_H5"] = dict(oracle_IDW_resid_sd=float(ro.std()), oracle_IDW_resid_mean=float(ro.mean()), frac_true_ground_outside_unary_cutoffs_with_oracle_labels=float(((ro < lo) | (ro > hi)).mean()))
    # beta = 0 (no MRF) vs 0.1, from PMF init
    b0 = trace(xc, g0, nb, beta=0.0); out["beta0_recall_rounds"] = [float(r["labels"].mean()) for r in b0]
    sg = trace(xc, g0, nb, sigma=0.4); out["sigma0.4_recall_rounds(diagnostic)"] = [float(r["labels"].mean()) for r in sg]
    # ---- H7 boundary
    bd = np.minimum.reduce([xc[:, 0], 60 - xc[:, 0], xc[:, 1], 60 - xc[:, 1]]); b = bd < 3
    out["boundary"] = dict(frac_points_within_3m=float(b.mean()), recall_border=float(fin["labels"][b].mean()), recall_interior=float(fin["labels"][~b].mean()), pmf_recall_border=float(g0[b].mean()), pmf_recall_interior=float(g0[~b].mean()))
    # uphill vs downhill half
    up = xc[:, 0] > 30; out["uphill_vs_downhill_recall"] = dict(downhill_x_lt30=float(fin["labels"][~up].mean()), uphill_x_gt30=float(fin["labels"][up].mean()))
    json.dump(out, open(f"experiments/steep_slope/diag_slope{slope}.json", "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))
