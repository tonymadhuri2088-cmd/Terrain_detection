# Verified limitations

Every statement below is backed by a stored experiment (pointer in brackets). "Production" means the five-round PMF + agent pipeline tagged `baseline-v1` and unchanged since commit `e35c29a`. Metrics: Type I = % of true ground rejected, Type II = % of true non-ground kept as ground.

## 1. Recall loss at the uphill boundary of steep planar terrain
- **What happens.** On a uniform plane, ground recall after five rounds is 1.00 up to slope 0.3, then 0.93 (0.4), 0.88 (0.5), 0.84 (0.6), 0.78 (0.8); PMF alone drops to 0.85 / 0.72 / 0.60 / 0.51 / 0.40 [`experiments/steep_slope/diag2.json`, Fig. 7b]. The loss is confined to a band along the *uphill* edge of the tile: on a 200 m tile at slope 0.6 the band is about 5-16 m wide, the rest is recalled 100 % after round 5 [diag3.json, Fig. 7d].
- **Why.** PMF's opening is truncated at the raster edge and rejects the uphill 10-16 m (its height tolerance of 0.3 m is smaller than the relief of one window); the agent's terrain estimate is an inverse-distance average of nearby ground, which has no uphill neighbours there and lags the true surface by about slope x centroid offset (about 0.9 m at slope 0.6). A point is re-admitted only when its height is within about +0.63 m of that estimate, so the ground boundary advances about 0.63 / slope = 1 m per round [FINDINGS.md, Fig. 7a].
- **Practical bound.** Loss depends on tile size: at slope 0.6 recall is 0.68 / 0.83 / 0.92 / 0.95 for 30 / 60 / 120 / 200 m tiles [Fig. 7e]; point density matters much less (0.76 at 0.3 pts/m^2, 0.87 at 8.9 pts/m^2) [Fig. 7f]. Operational advice (not an algorithm change): process tiles with an uphill buffer of at least 20 m and discard the buffer afterwards.
- **Seen on real data?** ISPRS samples with embankments (samp52, samp53) show elevated Type I (7.6 % and 11.7 % in the held-out run; Fig. 4), consistent with but not proven to be this mechanism.

## 2. More iterations buy steep-slope recall and pay in low-roof leakage
| variant | steep recall gain | ISPRS held-out F1 | Type I | Type II | low roof on slope leakage | runtime |
|---|---|---|---|---|---|---|
| production, 5 rounds | - | 96.12 | 4.01 | 6.41 | 86.65 % | 1x |
| E5, iterate to convergence | +0.086 | 96.46 (+0.33) | 3.19 | 7.02 (+0.62) | 91.09 % (+4.4) | 3.2x (samp11) |
| E6, conservative adaptive stop | +0.086 | 96.30 (+0.18) | 3.46 | 6.97 (+0.56) | 88.31 % (+1.66) | 2-5x |

(Leakage on synthetic seeds 200-209; ISPRS held-out numbers from the pre-registered grid.) Convergence needs 6-7 rounds at slope 0.3, 13-14 at 0.45, 24-26 at 0.6; on the ISPRS samples the median is 12 (range 3-45). The same mechanism that lets the ground front climb a hillside lets it climb onto a roof that is only about 1.5 m above the uphill ground (Fig. 8). E6's step-contact monitor stops the iteration at round 5 or 6 on 7 of 10 low-roof seeds, but never fires on the other 3, which run on to convergence (9-13 rounds) and produce the +1.66 point mean leakage; the monitor detects only about 2.7 % step contacts among the roughly 40 points added in the first leaking round, so it is a weak signal [`REPORT_E6.md`, Fig. 8].
**Why five rounds are retained.** (i) Both E5 and E6 failed the pre-registered acceptance rule (Type II must not rise by more than 0.5 point; roof leakage must not rise materially): they trade Type I for Type II, they do not dominate the baseline. (ii) Five was the largest value in an a-priori grid {1, 3, 5}; on the ISPRS grid the marginal gain is already flat (mean F1 over all settings 95.21 / 95.42 / 95.46 for 1 / 3 / 5 rounds), so five is "enough for typical scenes", not an optimum. (iii) Extra rounds cost 2-5x runtime. (iv) Five rounds is the configuration all earlier validation was done with. The limit is therefore a documented operating point, not a claim that more iterations are wrong.

## 3. Low objects below PMF's height tolerance
PMF accepts a point if it lies within dh = 0.3 m + 0.15 x (window - 3) m of the opened surface (cap 3 m). A flat 1.2 m roof of 20 x 20 m on flat ground is therefore kept as ground in about 99 % of its points by PMF and by every variant tried (E1-E6); a 1.5 m roof on a 0.3 slope leaks 87 % in production [`REPORT.md`, synthetic scenes `G_lowroof_flat`, `G_bigbld_low`]. The agent can only correct what PMF initialises correctly or what lies outside its +0.63 / -0.94 m acceptance interval (derived from sigma 0.2 and the hard-coded prior 0.5/15 and below-terrain penalty 6).

## 4. Near-ground Type I / Type II ambiguity
On all 15 ISPRS samples at the default setting (`error_anatomy.py`, `docs/tables/error_anatomy_output.txt`): of 7,670 objects wrongly kept as ground, 14.6 % are < 0.2 m, 20.3 % 0.2-0.5 m and 27.9 % 0.5-1 m above the true terrain (sum 62.8 %), 11.7 % 1-2 m, 13.5 % 2-5 m, 12.0 % > 5 m. Of 10,306 ground points wrongly removed, 86.7 % are within 0.2 m of the true terrain and 94.9 % within 0.5 m. Errors of this size are inside lidar vertical noise plus label noise and cannot be resolved from height alone; sliding the decision threshold only moves points between the two error types (A2: Type I 4.0 -> 2.0 %, Type II 6.4 -> 10.9 %; A3: the below-terrain penalty has no effect). Reported F1/Type I/Type II therefore have a floor set by the labels, not only by the algorithm.

## 5. Sensitivity to point density and tile size (production, default settings, no re-tuning)
Real ISPRS data, 15 samples (`experiments/limits/sensitivity.py`, `results/sensitivity_isprs_*.csv`):

| fraction of points kept (random, 3 seeds) | 100 % | 50 % | 25 % | 12.5 % |
|---|---|---|---|---|
| agent F1 (%) | 96.26 | 95.65 | 95.38 | 94.58 |
| agent Type II (%) | 6.86 | 8.62 | 9.80 | 12.89 |
| PMF F1 (%) | 94.21 | 94.28 | 94.32 | 93.93 |

| tile area kept (corner crop) | 100 % | 50 % | 25 % | 12.5 % |
|---|---|---|---|---|
| agent F1 (%) | 96.25 | 95.35 | 93.62 | 91.99 |
| agent Type II (%) | 6.85 | 7.18 | 10.99 | 10.53 |
| PMF F1 (%) | 94.20 | 93.65 | 92.38 | 90.57 |

Reading: halving density costs the agent about 0.6 F1 points and 12.5 % density about 1.7 points, mostly as more Type II; shrinking the tile costs more (4.3 points at 12.5 % of the area) because large buildings no longer fit inside PMF's 33 m window context and edge effects (limitation 1) occupy a larger share. The cell size (1 m) and window (33 m) were not re-tuned for these runs; re-tuning might reduce the loss (untested). On the *synthetic* city the agent is insensitive (F1 >= 0.999 from 0.25 to 8 pts/m^2, `sensitivity_density.csv`) while PMF's Type I grows from 0.7 % to 14.4 % because its minimum-surface raster picks up sensor-noise minima at high density; synthetic scenes are therefore not informative about real density effects.

## 6. Limits of height-only classification
The pipeline uses x, y, z only. Three attempts to add information did not help (all held-out, `cv/negative_results.md`): restricting to last/single returns on the USGS tile (F1 0.848 -> 0.831, DTM RMSE 0.231 -> 0.288 m); a segment-level plateau filter (F1 0.9626 -> 0.9623-0.9626 with a safe version, 0.9322 with a naive one); a gradient-boosted refinement on 16 geometric features (mean -0.4 F1 points, wins 7-9 of 15, p > 0.3; shape features alone 0.908). On the USGS forest tile Type II is 11.3 % at F1 0.848 against vendor labels. Intensity, return number / echo width, imagery or building footprints were not used and might separate vegetation, vehicles and kerbs; this is untested future work, not a result.

## 7. Evaluation caveats (apply to every number in this project)
- The 76-configuration grid was designed after seeing all 15 ISPRS samples (`AUDIT.md` section 4); leave-one-sample-out and leave-one-site-out select *within* that grid, so held-out F1 is optimistic by an unknown amount. Only 15 samples from 7 sites exist; p-values are uncorrected for the number of experiments (about 20 variants).
- ISPRS labels are manual, USGS labels are the vendor's algorithm; neither is a survey. DTM RMSE values are agreement with a DTM interpolated from those labels, not absolute vertical accuracy (`validation/VALIDATION_AUDIT.md`). Only synthetic scenes have true terrain.
- Synthetic scenes are idealised (planes, boxes, uniform density, no vegetation). They support mechanism tests, not performance claims.
- Run-time numbers were taken on a shared 4-core VM and vary by up to about 2x between sessions.
