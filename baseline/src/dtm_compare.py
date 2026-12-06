"""Compare each method's DTM with a DTM built from the reference ground points (USGS class 2).
Height differences in metres on a 1 m grid, ignoring a 5 m border."""
import sys, numpy as np
from lasio import read_las
from filters import remove_outliers, pmf, slope_filter, icm_refine
from dtm import build_dtm

xyz, ref = read_las(sys.argv[1]); keep = remove_outliers(xyz); xyz, ref = xyz[keep], ref[keep]
bounds = (*xyz[:, :2].min(0), *xyz[:, :2].max(0))
ref_dtm, _ = build_dtm(xyz[ref], 1.0, bounds)
g_p, terr = pmf(xyz, cell=1.0, max_window=33, slope=0.15)
out = {"PMF": g_p, "Slope": slope_filter(xyz, max_slope=1.0), "PMF+MRF": icm_refine(xyz, g_p, terr, sigma=0.2, beta=0.1, rounds=3)}
print(f"{'method':<10}{'RMSE (m)':>10}{'median |diff| (m)':>20}{'mean diff (m)':>16}")
for k, g in out.items():
    d = (build_dtm(xyz[g], 1.0, bounds)[0] - ref_dtm)[5:-5, 5:-5]
    print(f"{k:<10}{np.sqrt(np.mean(d**2)):>10.2f}{np.median(np.abs(d)):>20.2f}{d.mean():>16.2f}")
