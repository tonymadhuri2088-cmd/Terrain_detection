# Viva preparation

## 30-second summary
LiDAR gives a 3-D point cloud of everything the laser hit. To get the bare-earth surface (DTM) we must decide which points are ground. We start from a classical morphological filter (PMF), then use a small probabilistic agent: it estimates the terrain under every point from the points currently believed to be ground, models the height above that terrain with a Gaussian (ground) versus a flat prior (objects), smooths labels with an MRF solved by ICM, and repeats five times. Held-out F1 rises from 94.7 % to 96.1 % on the 15 ISPRS samples; the DTM is built by interpolating the ground points.

## Key numbers to remember
| item | number |
|---|---|
| held-out F1, PMF vs proposed (LOSO) | 94.66 -> 96.12 %, +1.46 points, 10/15 samples better, Wilcoxon p = 0.026 |
| Type I / Type II, PMF vs proposed | 5.3 / 9.4 % -> 4.0 / 6.4 % |
| leave-one-site-out F1 | 96.15 % |
| best / worst sample change | samp41 +6.8, samp22 +6.7 / samp53 -1.65 |
| decision interval of the agent | ground if -0.94 m <= height above estimated terrain <= +0.63 m |
| USGS window | F1 0.848 vs vendor labels; DTM agreement RMSE 0.231 m (PMF 0.256 m) |
| ISPRS DTM agreement | 0.95 m vs 1.72 m (without three PMF-failure samples: 0.89 vs 0.91 m) |
| synthetic truth | DTM RMSE 0.04 m vs 0.64 m (PMF) |
| speed | 0.3-0.6 s for 38,000 points; about 7 s for 320,000-500,000 points |
| tests | 27, all pass |
| experiments rejected | A1, A2, A3 (no gain), E1b-E6 (all under a pre-registered rule) |

## Questions and answers
**1. What is the AI content?** Probabilistic reasoning: a Markov Random Field over ground/non-ground labels (Gaussian likelihood on height above estimated terrain, flat object prior, Potts smoothness), inferred by Iterated Conditional Modes, alternating with terrain re-estimation (an EM-like loop).
**2. Why not just PMF?** PMF has one global height tolerance; it keeps large flat roofs and rejects steep ground. The agent refines PMF with a local terrain estimate; held-out F1 +1.46 points, p = 0.026.
**3. Does the MRF smoothness term matter?** No measurable effect (beta 0 vs 0.1: 95.37 vs 95.36). The gain comes from re-estimating terrain and the Gaussian height test. I report this rather than hide it.
**4. How do you know it is not overfitted?** Leave-one-sample-out and leave-one-site-out, a fixed grid, paired bootstrap and Wilcoxon, fresh synthetic seeds, pre-registered acceptance rules. Remaining caveat: the grid was designed after seeing all samples, so held-out F1 is still optimistic; only 15 samples/7 sites exist.
**5. Why five rounds?** It is the largest value in the pre-specified grid {1, 3, 5}; F1 flattens (95.21 / 95.42 / 95.46). More rounds (E5, E6) improve steep slopes and Type I but raise Type II and let ground labels climb onto low roofs, and cost 2-5x time. Neither met the pre-registered criteria, so five is a documented operating point, not an optimum.
**6. What is Type I / Type II?** Type I: true ground rejected (omission), Type II: objects kept as ground (commission). Type II contaminates the DTM with building/vegetation heights, Type I only thins it.
**7. What are the main failure cases?** (a) Uphill tile edge on steep planar terrain (recall 0.84 at slope 0.6); (b) low roofs (< ~1.5 m) that PMF's tolerance accepts; (c) near-ground ambiguity (62 % of remaining Type II is under 1 m); (d) small tiles and low density; (e) very large buildings (samp11).
**8. Why is the DTM RMSE "agreement" rather than accuracy?** The reference DTM is interpolated from labelled ground points (ISPRS manual labels, USGS vendor algorithm), not from independent survey points; sampling the reference at half density already changes it by 0.1-0.3 m. Only synthetic scenes have true terrain.
**9. Why does 0.95 m vs 1.72 m overstate the gap?** Three samples (41, 22, 42) dominate PMF's mean; without them 0.91 vs 0.89 m. Coverage is identical for both methods.
**10. How was the USGS data prepared and what is its CRS?** A 250 m window, thinned to 2 points/m^2, vendor classes 1 and 2 only. Source CRS EPSG:6350 + NAVD88; the cropped LAS has no CRS, so pass `--crs EPSG:6350`.
**11. What does "pre-registered" mean here?** For each experiment the acceptance criteria and parameters were written and committed before any judging run, fresh random seeds were used, and failed experiments are kept in the log (see `runs/DECISIONS.md`).
**12. What did you try that failed?** Local planes, medians, biases, segment filters, multi-return restriction, gradient boosting, padding, balanced neighbours, adaptive k, convergence, adaptive stopping. All are in the registry with numbers.
**13. Why stop at E6?** Further variants would increase the multiple-comparison burden on a 15-sample benchmark; the remaining limitation is mechanistic (uphill edge) and best handled by tiling with a buffer, which needs no algorithm change.
**14. Complexity and speed?** KD-tree neighbour queries O(n log n) once, each round O(n k); 125,000 points in about 1-2 s on 4 cores; memory under 0.5 GB.
**15. What would you do next?** Independent ground control for absolute accuracy; intensity / return-number features; tile buffering; re-tuning cell size for sparse data; a larger multi-site benchmark.
**16. Is the code reproducible?** Yes: pinned requirements, deterministic pipeline, 1140-row benchmark reproduced byte for byte, 27 tests, write guard that protects archived baseline results (`docs/REPRODUCIBILITY.md`).

## Things not to claim
"Accurate to 0.23 m" (it is agreement with labels); "MRF smoothness improves results" (it does not); "five iterations are optimal" (they are a retained operating point); "works for any terrain" (steep planar edges, low roofs, small tiles are documented limits); results from synthetic scenes as real-world performance.
