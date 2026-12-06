# Pre-registration: E1-E5 (written and committed BEFORE any variant was evaluated)
Production code (agent.py, filters.py, pipeline.py, main.py) is not modified. Variants live in experiments/steep_slope/variants.py; baseline = agent.refine / filters.pmf, reproduced bit-identically by the variant code with all options off (asserted).

## Variants (all numeric settings fixed here)
| id | single change | fixed settings |
|---|---|---|
| E1a | constant IDW terrain (= baseline), ablation reference | - |
| E1b | undamped weighted local-plane terrain (same 6 nearest ground points and IDW weights; intercept at the query point) | ridge 1e-6, no clamp |
| E1c | damped local plane | ridge 1.0 on both gradient terms (as in agent._ground_terrain slope estimate); correction (plane - constant) clamped to +-1.0 m |
| E2 | PMF min-surface raster padded by ceil(max_window/2/cell)+1 cells per side with linear extrapolation before the openings, cropped afterwards | per-edge slope = median over edge columns of (mean last 3 rows - mean of the 3 before)/3, clipped to +-1 cell height per cell; pad value = edge value + k*slope |
| E3 | direction-balanced ground neighbours | from the 16 nearest ground points take the 2 nearest in each of 3 equal 120-degree sectors (fill with nearest remaining to reach 6); constant IDW weights 1/(d+0.5)^2 |
| E4 | adaptive neighbour count | k=12 if 6th-nearest ground distance < 0.5 m; k=4 if > 2.0 m; else 6 |
| E5 | run rounds until convergence | stop when the fraction of labels changed in a round < 1e-4, max 60 rounds (the grid's `rounds` entries >0 therefore all collapse to this rule) |

## Evaluation (identical for every variant)
* Primary steep-slope: slopes 0.3/0.45/0.6 x tiles 60 m and 200 m (2.22 pts/m2) x FRESH seeds 100-109. Seeds 0-9 were used for diagnosis and are NOT used for judging.
* Guard scenes (seeds 100-109): flat; slope 0.3; 8 m building on flat; sparse; dense; synth city (synth.make_scene); diagonal tilt 0.6; sinusoid (max slope 0.6); 2 m terrace step on slope 0.3; NEW large building on slope (28x28 m flat roof, hillside slope 0.3, roof 3 m above the uphill-edge ground ("tall") or 1.5 m ("low")).
* ISPRS: evalkit grid (76 configs) with the variant plugged in, protocols.py unchanged: fixed / LOSO / LOSO-site, per-sample tables. USGS tile at the default configuration. Runtime and peak RSS per variant in separate processes.
* Terrain bias/RMSE: final-label terrain estimate minus true terrain, over all truly-ground points.
* E5 convergence count: smallest rounds with label-change fraction < 1e-4 (and, separately, smallest rounds within 0.001 of final recall).

## Decision rule (quantified before running)
A variant is a promotion CANDIDATE only if ALL hold:
1. Steep: mean recall over (slope 0.45, 0.6) x (60, 200 m) improves by >= 0.02 absolute on fresh seeds, and no (slope,size) cell is worse than baseline by > 0.005.
2. Flat/ISPRS: flat-scene F1 not below baseline by > 0.002; ISPRS LOSO and LOSO-site mean F1 not below baseline by > 0.2 F1 points, paired-bootstrap CI lower bound > -1.0, no sample worse by > 2.0 points, mean Type II not up by > 0.5 points.
3. Guards: roof leakage (Type II on building scenes) not up by > 0.5 points absolute, legitimate-hillside recall not down by > 0.5 points, in every guard scene.
4. Protocol integrity: variant run through the patched runner with options off reproduces runs/baseline_v1/grid.csv exactly.
5. All 26 existing tests plus new regression tests pass.
Otherwise REJECT. No promotion without the user's explicit approval.

## Amendment 1 (committed before any evaluation on seeds 100-109, ISPRS or USGS)
* Implementation bug found in the smoke test (throw-away seeds 998/999 only): E1b was run with the default ridge 1.0 instead of the pre-registered 1e-6, which made it identical to E1c. Fixed (E1b: ridge 1e-6, no clamp).
* Smoke test also showed that the pre-registered E1c (ridge 1.0 + clamp 1.0 m) is so over-damped that it is almost the constant estimator (terrain bias -0.81 m vs -0.82 m). It is kept unchanged as pre-registered, and ONE additional damped setting is added before evaluation: **E1d = ridge 0.01, clamp +-1.0 m**, chosen from a 5-value ridge scan on the two smoke seeds (not judged, not ISPRS). The E1 ablation is therefore: E1a constant, E1b undamped, E1c ridge 1.0, E1d ridge 0.01 (all clamp 1.0 except E1b).
* Consequence for the decision rule: E1b, E1c and E1d are each judged separately by the same rule; the family's multiple-testing is noted in the report.
