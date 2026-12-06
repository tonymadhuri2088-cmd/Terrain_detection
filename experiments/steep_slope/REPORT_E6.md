# E6 – Conservative adaptive iteration: report

**Decision: REJECTED.** Production code untouched (26/26 tests pass: 4 + 22). Pre-registration: `PREREG_E6.md` (committed before judging). No further variants will be created.

## 1. Specification (as pre-registered)
Baseline rounds 1..5 unchanged; then extra rounds one at a time. A round is rejected and iteration stops if >=20 ground points were newly added and more than 2% of them have a ground-labelled 8-NN neighbour with |dz| > 0.5 m + 1.0 x horizontal distance (step-contact monitor, prediction-time only, no labels). Also stops when <1e-4 of labels change, or at 60 rounds. Development on seeds 300-309 only; judging on fresh seeds 200-209; ISPRS LOSO protocol unchanged.

## 2. Results vs baseline and E5 (synthetic, seeds 200-209; ISPRS LOSO)
| metric | baseline | E5 | E6 | rule |
|---|---|---|---|---|
| steep-slope recall gain (mean) | - | +0.0856 | +0.0856 | must improve: PASS |
| G_bigbld_low roof leakage (Type II) | 86.65 | 91.09 | 88.31 (+1.66) | no significant increase: FAIL |
| low-roof downhill-3 m band leak | 38.2 | 60.0 | 46.5 | - |
| ISPRS LOSO F1 | 96.12 | +0.33 | 96.30 (+0.18 [+0.02,+0.37], 6/4 samples, p=0.203) | - |
| ISPRS LOSO Type II change | - | +0.62 | +0.56 | <= +0.5: FAIL |
| ISPRS LOSO-site Type II change | - | - | +0.53 | <= +0.5: FAIL |
| hillside (sine/step/diag) removal | - | - | no meaningful removal | PASS |
| tests | 26/26 | | 26/26 | PASS |

Mean stop round on G_bigbld_low: E6 6.8 vs E5 9.8 (leakage front is partly caught: 7 of 10 seeds stopped by step contact at round 5-8, 3 never triggered and ran to convergence). Steep 0.6 slope: both stop at ~24 rounds, so E6 gives up nothing there.

Per-round (mean over 10 seeds): low-roof Type II 39.2 (r1) -> 73.2 (r3) -> 86.7 (r5) -> 89.0 (r6) -> 91.1 (r10+). Steep 0.6 Type I 20.2 -> 18.2 -> 16.2 (r5) -> 11.2 (r10) -> 0.9 (r20). Figures: `results/fig_e6_rounds.png`, `results/fig_e6_guard_scenes.png`.

## 3. ISPRS per sample (LOSO, default config)
| sample | baseline F1 | E5 dF1 | E6 dF1 | base Type I | E6 dType I | base Type II | E6 dType II |
|---|---|---|---|---|---|---|---|
| samp11 | 91.10 | -0.15 | +0.11 | 11.70 | -2.05 | 7.47 | +2.95 |
| samp12 | 96.89 | +0.05 | -0.05 | 1.58 | +0.03 | 4.96 | +0.09 |
| samp21 | 98.74 | -0.05 | -0.05 | 0.15 | -0.01 | 8.42 | +0.38 |
| samp22 | 97.49 | -0.00 | +0.00 | 2.16 | +0.00 | 6.33 | +0.00 |
| samp23 | 94.29 | +0.78 | +0.00 | 6.00 | +0.00 | 5.99 | +0.00 |
| samp24 | 96.75 | +0.02 | +0.02 | 2.63 | -0.04 | 10.35 | +0.00 |
| samp31 | 96.99 | -0.04 | -0.04 | 0.37 | +0.00 | 6.79 | +0.11 |
| samp41 | 94.68 | +0.66 | +0.66 | 7.02 | -1.41 | 3.41 | +0.20 |
| samp42 | 95.10 | -0.15 | -0.15 | 0.39 | +0.00 | 4.09 | +0.14 |
| samp51 | 98.50 | +0.00 | +0.00 | 0.24 | +0.00 | 10.06 | +0.00 |
| samp52 | 95.57 | +0.51 | +0.47 | 7.55 | -1.04 | 8.68 | +1.48 |
| samp53 | 93.69 | +1.37 | +0.00 | 11.67 | +0.00 | 5.33 | +0.00 |
| samp54 | 96.23 | +0.00 | +0.00 | 1.21 | +0.00 | 5.62 | +0.00 |
| samp61 | 97.92 | +1.05 | +1.05 | 3.97 | -2.08 | 3.15 | +1.41 |
| samp71 | 97.89 | +0.96 | +0.70 | 3.47 | -1.57 | 5.48 | +1.69 |

## 4. Runtime and memory (median seconds / peak RSS MB)
| variant | samp11 | steep 200 m | USGS tile |
|---|---|---|---|
| baseline | 0.36 / 98 | 1.02 / 127 | 1.30 / 142 |
| E5 | 1.14 / 98 | 3.42 / 127 | 2.24 / 141 |
| E6 | 0.79 / 96 | 6.39 / 124 | 4.25 / 137 |

The E6 steep200 and USGS timings are noisier than they should be: an isolated re-timing of the full refinement on the same 200 m steep tile gave 5.67 s (E5) vs 5.65 s (E6), so the cost is the number of rounds (~24), roughly 0.2-0.25 s per round, not the monitor. Honest summary: 2-5x baseline on slope-heavy tiles. Memory is unchanged. USGS tile F1 0.8484 -> 0.8497 (Type I 0.66 -> 0.27 %, Type II 11.34 -> 11.40 %).

## 5. Acceptance outcome
Fails criterion 2 (roof leakage +1.66 points on the low-roof-on-slope guard) and the ISPRS Type II limit (+0.56 LOSO, +0.53 LOSO-site vs 0.5). Passes steep-slope recall, hillside preservation, per-sample reporting and tests. Rejected per the pre-registered rule.

## 6. Updated research limitations
1. Steep planar slopes (>= ~0.45): PMF persistently rejects a 10-16 m uphill-edge band; the five-round agent regrows it ~1 m/round, so recall is lost. More rounds recover it (E5/E6) but at the cost below.
2. Extra iterations also let ground labels creep onto low roofs adjoining slopes (roof leakage 87 -> 91 %); the step-contact monitor catches the leak front only weakly (about 2.7 % of ~40 added points; 3/10 seeds never trigger).
3. Roofs lower than PMF's height tolerance at their window scale (1.2 m roof on flat) leak ~99 % under every variant tried; this is a PMF limit, not an agent limit.
4. Low roofs on slopes leak ~87 % at baseline.
5. Variants E1-E6 all fail the pre-registered rules; the limitation is documented, not fixed. A fix likely needs a different first-stage filter rather than agent changes.
