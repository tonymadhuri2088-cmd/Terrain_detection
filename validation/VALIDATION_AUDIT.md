# Independent audit of the DTM validation experiments

Script: `validation/audit.py` (read-only; `PYTHONPATH=. python validation/audit.py usgs|isprs|synth`). Raw results: `validation/results/{usgs_audit.json, isprs_dtm_audit.json, isprs_dtm_audit.csv, synthetic_absolute.csv}`.

**Headline.** Every DTM number in this project measures *agreement between the DTM interpolated from predicted ground and a DTM interpolated from labelled ground points*. None is an absolute terrain accuracy. The only place where absolute truth exists is the synthetic scenes (section 3).

## 1. The 0.95 m vs 1.72 m comparison (ISPRS, not USGS)
These numbers come from `dtm_eval.py` on the 15 ISPRS samples (reference = DTM from the ISPRS *reference ground labels*), not from the USGS tile. They are the mean over samples of the per-sample RMSE, with the configuration chosen by leave-one-sample-out.

| check | result |
|---|---|
| identical spatial coverage for both methods? | **Yes.** Same reference DTM, same grid bounds, same 5 m border; the valid-cell mask and cell count are identical for PMF and agent on all 15 samples (`masks_identical_all_samples = true`). |
| reproduced values | mean of per-sample RMSE: PMF 1.721 m, agent 0.950 m. |
| robustness | median of per-sample RMSE 0.846 vs 0.811 m; cell-pooled RMSE 1.58 vs 1.09 m; agent better on 10 of 15 samples (Wilcoxon p = 0.12, `runs/DECISIONS.md`). Bootstrap over samples, 95% CI of the mean difference: [0.05, 1.76] m. |
| what drives the gap | Three PMF failures: samp41 7.43 m, samp22 4.54 m, samp42 2.90 m. Without those three samples the means are **0.91 m (PMF) vs 0.89 m (agent)**, i.e. practically equal. |
| noise floor | Rebuilding the reference DTM from a random half of the reference ground points changes it by RMSE 0.28 m (mean over samples). Differences of a few centimetres are inside that floor. |
| asymmetry | 520 reference-ground points (all samples) are removed by the outlier filter before prediction, so they can never be predicted ground, for either method. Negligible and identical for both methods. |
| convex hull / NoData | Mean 99.3 % of cells lie inside the convex hull of the reference ground; the rest are nearest-neighbour filled. No cell is NoData. |

Correct wording: "On the ISPRS samples the agent's DTM agrees with the labelled-ground DTM at 0.95 m mean RMSE versus 1.72 m for PMF; the difference comes almost entirely from three samples where PMF keeps large objects as ground; on the other twelve the two are within 0.03 m."

## 2. USGS 3DEP tile (San Francisco, 2018)
| item | finding |
|---|---|
| **CRS** | Source LAZ: NAD83(2011) / Conus Albers (EPSG:6350) + NAVD88 height, metres. **`tile_crop.las` carries no CRS** (`prepare_usgs.py` writes through `write_las`, which drops it) and the legacy `results/*/usgs_tile/dtm.tif` (made before hardening) have no CRS and no NoData tag. The current CLI writes CRS and NoData when given `--crs EPSG:6350` (checked in the final software verification). Horizontal CRS is the same throughout because no reprojection ever happens. |
| **Coordinate alignment** | Crop is an exact subset of the source: 100 % of crop points found in the source within 1e-9 m in 3-D, max dz 3e-14 m; class labels equal for 99.999 %. Raster alignment: sampling the DTM at the ground points gives RMSE 0.12 m with the correct pixel convention, 0.28-0.33 m with a 1 m shift and 1.09 m with a 5 m shift, so the origin/orientation convention is correct. |
| **Raster resolution** | 1 m cells, 250 x 250 grid (240 x 240 = 57,600 cells after the 5 m border). Ground density is only 0.49 points/m^2 (crop thinned at random, seed 0, to 2 points/m^2 in total), i.e. about one ground point per two cells: the raster is finer than the data support and is an interpolation. |
| **NoData** | Both DTMs are full grids (linear inside the hull, nearest outside); only 0.1 % of reference cells are outside the reference-ground hull. No NoData cells enter the RMSE; the same 57,600 cells are used for both methods. |
| **RMSE calculation** | sqrt(mean(d^2)) over the 240 x 240 interior cells, d = DTM(predicted ground) - DTM(USGS class 2). Recomputed independently: PMF **0.256 m**, agent (production, 5 rounds) **0.231 m**. The older README figure (0.23) used 3 rounds and happens to agree; the 5-round value is 0.231. |
| **Uncertainty** | 25 m block bootstrap (spatial dependence), 95 % CI: PMF [0.19, 0.28], agent [0.165, 0.24] m. Paired difference PMF - agent: 0.025 m, CI [0.007, 0.066]: real but tiny, and far below the 0.099 m noise floor of the reference itself (half vs full reference ground). RMSE shrinks with a wider border (0.231 / 0.224 / 0.206 m for 5 / 10 / 20 m), so edge extrapolation contributes. |
| **Reference provenance** | USGS class 2 is the data vendor's algorithmic classification of the *same* laser points (not a field survey, not an independent DEM). Only 74-76 % of our predicted ground are USGS ground points (point-level precision ~0.74), so the sets differ, but both come from the same returns and the same thinned subset. |
| **Verdict** | The 0.23 m figure is agreement with the vendor-classified ground surface at 1 m resolution. It is **not** the absolute vertical accuracy of the DTM. Absolute accuracy would need independent ground control (surveyed checkpoints) which this project does not have. |

## 3. Where absolute truth exists: synthetic scenes
Five synthetic city scenes (seeds 200-204, `G_city`): RMSE against the *true analytic terrain*: PMF 0.64 m, agent 0.04 m; the label-based DTM itself is 0.035 m from the true terrain, so on synthetic data the label-DTM comparison is an accurate proxy (agent vs label DTM 0.007 m). This justifies absolute-accuracy statements for synthetic data only; the synthetic generator was written by the author and is easier than real terrain.

## 4. Recommended wording
- Allowed: "DTM agreement with the labelled ground surface (ISPRS: 0.95 m vs 1.72 m; USGS: 0.23 m vs 0.26 m RMSE)"; "on synthetic scenes with known terrain, RMSE 0.04 m vs 0.64 m".
- Not allowed: "the DTM is accurate to 0.23 m", "terrain accuracy", "ground truth" for ISPRS or USGS labels.
