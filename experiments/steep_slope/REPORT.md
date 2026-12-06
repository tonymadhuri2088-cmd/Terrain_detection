# E1-E5 steep-slope experiments: final report (production code untouched)
Pre-registered in PREREG.md (+ Amendment 1) before evaluation. Fresh seeds 100-109 for all synthetic judging; ISPRS via the unchanged evalkit grid and protocols.py (variant "B" run through the same patched runner reproduces runs/baseline_v1/grid.csv exactly: 1140/1140 rows identical); USGS tile at the default configuration (labels there are automatic, indicative only).

## Comparison table (B = baseline; rule rows are the pre-registered decision rule applied mechanically)
|                                    |       B |     E1b |     E1c |     E1d |      E2 |      E3 |      E4 |      E5 |
|:-----------------------------------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| steep_mean_recall(0.45,0.6)        |  0.9138 |  1      |  0.9204 |  0.9913 |  1      |  0.9132 |  0.9161 |  1      |
| recall_uphill_edge                 |  0.5079 |  1      |  0.5462 |  0.9508 |  1      |  0.5047 |  0.5209 |  0.9999 |
| recall_interior                    |  1      |  1      |  1      |  1      |  1      |  1      |  1      |  1      |
| terr_bias                          | -0.2127 |  0.0001 | -0.1814 | -0.0012 |  0.0001 | -0.236  | -0.2012 |  0.0001 |
| terr_rmse                          |  0.7524 |  0.0199 |  0.6681 |  0.0272 |  0.0493 |  0.759  |  0.7197 |  0.0493 |
| flat_F1                            |  1      |  1      |  1      |  1      |  1      |  1      |  1      |  1      |
| LOSO_F1                            | 96.1221 | 95.0866 | 96.0644 | 96.1568 | 95.5259 | 96.0003 | 96.2074 | 96.4556 |
| LOSO_dF1                           |  0      | -1.0355 | -0.0577 |  0.0348 | -0.5961 | -0.1218 |  0.0853 |  0.3335 |
| site_dF1                           |  0      | -0.9602 | -0.1104 | -0.0267 | -0.6508 | -0.1636 |  0.0098 |  0.3407 |
| LOSO_TypeI                         |  4.0068 |  5.0306 |  4.5235 |  4.1343 |  4.1095 |  4.7661 |  3.9997 |  3.1913 |
| LOSO_TypeII                        |  6.4095 |  8.8239 |  5.5929 |  6.1422 |  7.4834 |  5.3797 |  6.1568 |  7.0248 |
| LOSO_worst                         |  0      | -6.6406 | -2.2227 | -3.0532 | -3.1491 | -2.2912 | -0.2572 | -0.153  |
| guard_max_leak_increase_pts        |  0      |  5.5979 |  0      |  0      |  0      |  0      |  0.7156 |  4.2013 |
| guard_max_hillside_recall_drop_pts |  0      |  0.6344 |  0.185  |  0.6119 |  0      |  0.5166 |  0.0074 |  0.067  |
| guard_max_TypeI_increase_pts       |  0      |  0.105  |  0.03   |  0.1013 | 49.5249 |  0.5788 |  0      |  0.004  |
| time_x_samp11                      |  1      |  1.2507 |  1.2312 |  1.2423 |  1.0167 |  2.2702 |  1.3677 |  3.1643 |
| mem_x_samp11                       |  1      |  1.2143 |  1.1939 |  1.2143 |  1      |  1.3469 |  1.0918 |  1      |
| rule1_steep                        |  0      |  1      |  0      |  1      |  1      |  0      |  0      |  1      |
| rule2_flat_ISPRS                   |  1      |  0      |  0      |  0      |  0      |  0      |  1      |  0      |
| rule3_guards                       |  1      |  0      |  1      |  0      |  0      |  0      |  0      |  0      |
| promote                            |         |  0      |  0      |  0      |  0      |  0      |  0      |  0      |

Columns: steep = slopes 0.45 and 0.6, 60 m and 200 m tiles, 10 fresh seeds; terr_bias/terr_rmse = final-label terrain estimate minus true terrain over true-ground points; LOSO_* = leave-one-sample-out ISPRS (15 samples), `LOSO_worst` = worst single-sample F1 change in points; `guard_*` = worst case over the 11 guard scenes, in percentage points vs baseline; time_x / mem_x = runtime and peak RSS relative to baseline on samp11.

## E1 ablation (identical conditions)
| terrain model | steep terr RMSE (m) | steep recall | LOSO F1 | LOSO Type I / II (%) | roof leakage, tall building on slope |
|---|---|---|---|---|---|
| E1a constant (baseline) | 0.752 | 0.914 | 96.12 | 4.01 / 6.41 | 0.0% |
| E1b undamped plane | 0.020 | 1.000 | 95.09 | 5.03 / 8.82 | **5.6%** |
| E1c ridge 1.0 + clamp 1 m (as pre-registered) | 0.668 | 0.920 | 96.06 | 4.52 / 5.59 | 0.0% |
| E1d ridge 0.01 + clamp 1 m (amendment) | 0.027 | 0.991 | 96.16 | 4.13 / 6.14 | 0.0% |

## Decisions
| id | decision | reason (pre-registered criteria) |
|---|---|---|
| E1b undamped plane | REJECT | Fixes steep terrain (RMSE 0.02 m) but leaks 5.6% of a tall roof on a slope, Type II +2.4 on ISPRS, LOSO F1 -1.04, samp22 -6.6. |
| E1c heavily damped plane | REJECT | Over-damped: behaves almost like the constant estimator; steep gain +0.006 (< 0.02); samp41 -2.2. |
| E1d moderately damped plane | REJECT (near miss) | Passes steep (+0.077; edge recall 0.95) and mean ISPRS (LOSO +0.03, site -0.03, CI lower -0.50), no building leakage. Fails on samp41 (-3.05 F1 points, limit 2.0) and a marginal hillside-recall drop of 0.61 points at the 2 m terrace guard (limit 0.5). |
| E2 padded PMF | REJECT | Fixes the steep edge band at its source (recall 1.00) but extrapolating over 17 cells destroys curved hillsides: sinusoid scene loses 49.5% of ground; LOSO -0.60, samp41 -3.15, samp42 -3.14. |
| E3 direction-balanced neighbours | REJECT | No steep effect (as predicted: no uphill ground exists at the edge), 2.3x runtime, samp41 -2.3. |
| E4 adaptive k | REJECT | No steep effect (+0.002), +0.7 points leakage on the low-roof scene. Harmless on ISPRS (+0.09). |
| E5 run to convergence | REJECT under the rule | Steep recall 1.00 and ISPRS LOSO +0.33 (CI [+0.10,+0.59], 8 wins / 5 losses, p = 0.10, worst sample -0.15), Type I 4.0 -> 3.2. But Type II 6.4 -> 7.0 (+0.62, > 0.5 limit) and +4.2 points roof leakage on the low building on a slope; 3.2x runtime. The most promising candidate; fails only the Type II / leakage clauses. |

**No candidate satisfies the pre-registered rule: the original algorithm is retained.**

## E5 convergence (tolerance: < 1e-4 of labels change in a round)
Steep 60 m / 200 m tiles: slope 0.3 -> 6-7 rounds; 0.45 -> 13-14; 0.6 -> 24-26 (within 0.001 of final ground fraction: 5, 12, 22-23). ISPRS: median 12, range 3-45 (samp61 45, samp53 29, samp11 25). USGS: 11. Cap of 60 never reached (0 of 85 runs). A fixed round count therefore cannot be both small and sufficient for steep terrain.

## New finding about the baseline (not caused by any variant)
A 28 x 28 m flat roof only 1.5 m above the uphill ground on a 0.3 hillside is classified as ground in 87% of its points by the baseline (Type II 86.97%); the uphill 3 m of the roof leaks 99%. The 5-round limit is what stops the leak spreading; E5 raises it to 91%. This is a real limitation of the terrain-estimation agent, separate from the steep-slope recall issue.

## Runtime / memory (median of 3, fresh process; peak RSS in MB)
See results/bench.jsonl and fig_isprs_runtime.png. samp11: baseline 0.36 s / 98 MB; E1 0.44-0.45 s / 117-119 MB; E2 0.37 s / 98 MB; E3 0.82 s / 132 MB; E4 0.49 s / 107 MB; E5 1.14 s / 98 MB. 200 m steep tile (89k points): baseline 1.02 s / 127 MB, E5 3.4 s, E3 2.1 s / 210 MB.

## Files
comparison_table.md, comparison_full.csv, isprs_per_sample_loso.md (per-sample P/R/F1/Type I/II for every variant), isprs_per_sample_dF1.csv, synth_*_all.csv (every scene x seed), e5_convergence.csv, bench.jsonl, fig_terrain_error.png, fig_guard_scenes.png, fig_isprs_runtime.png; ISPRS grids runs/steep_<variant>/.

## Caveats
* Seven variants (eight E1 settings counting the amendment) were judged; the ISPRS p-values are not multiplicity-corrected and the held-out protocols select inside a grid that was designed with all samples in view.
* The guard scenes and steep scenes are synthetic and idealised (planar, uniform density, no vegetation).
* The E1d near-miss depends on the 2.0-point per-sample limit (samp41 -3.05) and on the 0.5-point hillside limit (-0.61 at one scene); both limits were set before the run.
