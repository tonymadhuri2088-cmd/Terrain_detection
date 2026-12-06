"""Does the multi-return information (USGS tile) help?  Bare earth is, physically, the LAST thing a laser pulse hits,
so first/intermediate returns of a multi-return pulse cannot be ground.  CAVEAT: USGS's own class-2 labels were made
with the same rule, so agreement with them is partly circular; the DTM RMSE against the USGS ground DTM is the same
reference.  This shows what the extra attribute does, not an independent proof."""
import numpy as np
from filters import remove_outliers, pmf, slope_filter, icm_refine
from dtm import build_dtm
from evaluate import metrics
d = np.load("data/usgs/tile_crop_attrs.npz"); xyz, ref, rn, nr = d["xyz"], d["ground"], d["rn"], d["nr"]
cand = (rn == nr)                                           # single or last return
bounds = (*xyz[:, :2].min(0), *xyz[:, :2].max(0))
ref_dtm, _ = build_dtm(xyz[ref], 1.0, bounds)
def run(sub_mask, label):
    idx = np.where(sub_mask)[0]; x = xyz[idx]; keep = remove_outliers(x); xc = x[keep]; ic = idx[keep]
    g_pmf, terr = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    out = {"PMF": g_pmf, "Slope": slope_filter(xc), "PMF+MRF": icm_refine(xc, g_pmf, terr, sigma=0.2, beta=0.1, rounds=5)}
    print(f"\n{label}: {len(idx):,} candidate points")
    for k, g in out.items():
        full = np.zeros(len(xyz), bool); full[ic[g]] = True; m = metrics(full, ref)
        dtm, _ = build_dtm(xyz[full], 1.0, bounds); e = (dtm - ref_dtm)[5:-5, 5:-5]; e = e[np.isfinite(e)]
        print(f"  {k:8s} precision {m['precision']:.3f} recall {m['recall']:.3f} F1 {m['f1']:.3f}  type2 {m['type2']*100:.1f}%  DTM RMSE vs USGS-ground DTM {np.sqrt(np.mean(e**2)):.3f} m")
run(np.ones(len(xyz), bool), "All points (no return information)")
run(cand, "Last/single returns only (return information used)")
