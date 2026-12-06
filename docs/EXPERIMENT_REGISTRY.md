# Experiment registry

One row per experiment. **Status** is ACCEPTED (part of production), REJECTED (tested, not adopted) or ANALYSIS (measurement, no change proposed). Production = `baseline-v1` agent. Acceptance rules were written before the runs (`runs/DECISIONS.md`, `experiments/steep_slope/PREREG.md`, `PREREG_E6.md`). Held-out numbers: leave-one-sample-out (LOSO) mean over 15 ISPRS samples, F1 / Type I / Type II in %; "dF1" is paired against production with a bootstrap 95 % CI over samples. Full machine-readable table: `docs/tables/protocol_all_runs.csv`.

## Seeds
| purpose | seeds |
|---|---|
| steep-slope diagnosis (synthetic) | 0-9 |
| E1-E5 judging (synthetic, fresh) | 100-109 |
| E6 development (monitor design only) | 300-309 |
| E6 judging (fresh) | 200-209 |
| smoke tests | 998, 999 |
| validation audit synthetic, sensitivity | 200-204 |
| USGS crop thinning, noise-floor halves | numpy `default_rng(0)` |
| ISPRS thinning (sensitivity) | 0, 1, 2 |
| synthetic demo (`main.py` with no input) | `--seed 0` |
Production classification is deterministic (no random numbers).

## A. Baseline and ablations
| ID | what | configuration | result | status | reproduce |
|---|---|---|---|---|---|
| B0 | Baseline v1: outlier filter + PMF + 5-round IDW/Gaussian MRF-ICM | `configs/default.json` (cell 1.0, window 33, pmf slope 0.15, sigma 0.2, beta 0.1, rounds 5, 8 neighbours); grid in `runs/baseline_v1/config.json` | LOSO 96.12 / 4.01 / 6.41 vs PMF 94.66 / 5.32 / 9.38; dF1 +1.46 [+0.36, +2.78], 10 wins / 5 losses, Wilcoxon p = 0.026; LOSO-site 96.15 | ACCEPTED (reference) | `python evalkit.py <new_id>` then `python protocols.py <new_id>`; byte-identical rerun verified (1140/1140 rows) |
| B1 | Ablation of sigma / beta / rounds (grid marginals, mean F1 over 15 samples) | same grid | rounds 1/3/5: 95.21/95.42/95.46; sigma .15/.2/.3: 95.50/95.49/95.11; beta 0/0.1: 95.37/95.36; plain PMF 94.44. The Potts neighbour term has no measurable effect; the gain comes from re-estimating terrain and the Gaussian height test | ANALYSIS (config kept) | `docs/tables/ablation_marginals.md` from `final/make_tables.py` |
| B2 | Single-round MRF (earlier version) vs PMF | sigma 0.3, beta 0.6, 1 round | 94.6 vs 94.7: no gain over tuned PMF | superseded by B0 | `cv/cv_summary.md` |
| N1-N3 | Local plane (8, 12 pts) / median terrain / object-ground bias in the agent | `cv/negative_results.md` | mean F1 0.9612 / 0.9592 / 0.9574 / ~0.9626 vs 0.9626 (all-sample, not held-out) | REJECTED | historical: option removed from `filters.py`; plane variants are re-tested under protocol as E1 |
| N4 | Segment-level plateau removal (v1, v2) | `experiments/segments.py`, `seg_test.py` | F1 0.9626 -> 0.9322 / 0.9623-0.9626 | REJECTED | `python experiments/seg_test.py` |
| N5 | USGS multi-return restriction | `experiments/returns_test.py` | F1 0.848 -> 0.831; RMSE 0.231 -> 0.288 m | REJECTED | script in `experiments/` |
| N6 | Gradient-boosted refinement (16 features) | `experiments/learned_loo.py`, `learned_thr.py` | LOSO F1 0.9587 / 0.9583 vs 0.9626 | REJECTED | scripts in `experiments/` |

## B. Phase 4 experiments A1-A3 (protocol run, 76-config grid each)
| ID | change | LOSO F1 / Type I / Type II | dF1 [95 % CI], wins/losses, p | status and reason | reproduce |
|---|---|---|---|---|---|
| A1 | ground point may not help estimate its own terrain (`self_exclude=True`) | 95.26 / 4.33 / 8.77 | -0.86 [-1.44, -0.33], 5/10, 0.018 | REJECTED: significantly worse | `python evalkit.py A1_self_exclude self_exclude=True` |
| A2-0.5 | slope-adaptive sigma, gain 0.5 | 96.55 / 1.97 / 10.90 | +0.43 [-0.14, +1.05], 9/6, 0.277 | REJECTED: CI includes 0, 6 losses; shifts errors (Type II +4.5), DTM RMSE vs reference +0.09 m | `... A2_adapt_0.5 adapt_gain=0.5` |
| A2-1.0 | gain 1.0 | 95.67 / 3.66 / 12.28 | -0.45 [-1.07, +0.19], 4/11, 0.121 | REJECTED | `... A2_adapt_1.0 adapt_gain=1.0` |
| A3 | below-terrain penalty 2 / 4 / 10 (production 6) | 96.21 / 96.15 / 96.11 | +0.09 / +0.03 / -0.01, all p > 0.27 | NO EFFECT, left at 6 | `... A3_below_2 below_pen=2.0` etc. |
Configs: `runs/<id>/config.json`; raw scores `runs/<id>/grid.csv`; reports `runs/<id>/report.md`.

## C. Steep-slope investigation (diagnosis, then E1-E6)
Diagnosis (ANALYSIS): `experiments/steep_slope/FINDINGS.md`, `diag*.py`, Fig. 7. Pre-registered rule (PREREG.md): steep recall gain >= 0.02; held-out F1 not worse and no sample worse by more than 2.0 points; no guard-scene leakage increase > 0.5 pt; hillside recall drop <= 0.5 pt; Type II +<= 0.5 pt (E6 amendment).
| ID | change | steep gain | LOSO dF1 | LOSO Type II change | worst sample | status and reason |
|---|---|---|---|---|---|---|
| E1b | undamped local plane terrain | +0.086 | -1.04 | +2.41 | samp22 -6.6 | REJECTED: leaks 5.6 % of a tall roof on slope |
| E1c | plane, ridge 1.0 + clamp 1 m | +0.007 | -0.06 | -0.82 | samp41 -2.2 | REJECTED: over-damped, no steep gain |
| E1d | plane, ridge 0.01 + clamp 1 m (Amendment 1) | +0.078 | +0.04 | -0.27 | samp41 -3.05 | REJECTED (near miss): per-sample limit 2.0 and hillside drop 0.61 pt violated |
| E2 | PMF with padded raster | +0.086 | -0.60 | +1.07 | samp42 -3.1 | REJECTED: destroys curved hillsides (sinusoid -49.5 % ground) |
| E3 | direction-balanced neighbours | -0.001 | -0.12 | -1.03 | samp41 -2.3 | REJECTED: no steep effect, 2.3x runtime |
| E4 | adaptive k | +0.002 | +0.09 | -0.25 | -0.26 | REJECTED: no steep effect, +0.7 pt roof leakage |
| E5 | iterate to convergence (tol 1e-4, max 60) | +0.086 | +0.33 | +0.62 | -0.15 | REJECTED: Type II > +0.5, roof leakage +4.2 pt, 3.2x runtime |
| E6 | conservative adaptive iteration (step-contact monitor) | +0.086 | +0.18 | +0.56 | -0.15 | REJECTED: roof leakage +1.66 pt, Type II +0.56 / +0.53 (site) > 0.5 |
Reproduce an ISPRS leg: `python -m experiments.steep_slope.run_isprs E5 <part> <parts>` (evalkit grid with the variant patched in; variant "B" reproduces `runs/baseline_v1/grid.csv` exactly). Synthetic leg: `SEED0=100 python -m experiments.steep_slope.run_synth E5 all` (E6: `SEED0=200`). Tables: `python -m experiments.steep_slope.report`, `python -m experiments.steep_slope.e6_rounds`. Variant parameters: `experiments/steep_slope/variants.py::VARIANTS`; E6 parameters (theta 0.5 m, max_grad 1.0, f_max 0.02, min_added 20, tol 1e-4, max 60): `e6.py`, frozen in `PREREG_E6.md` (the monitor's slope normalisation was fixed once on development seeds 300-309 and documented there). No further variants were created after E6 by decision of the project owner.

## D. Phase 6-7 hardening
Rewritten CLI (`main.py`, original in `runs/main_v1_original.py.txt`), validated LAS/GeoTIFF I/O, edge-case tests. ACCEPTED: behaviour-preserving, `pipeline.classify` reproduces the baseline confusion counts on all 15 samples (re-verified in `docs/VERIFICATION_REPORT.md`).

## E. Error anatomy and characterisation (ANALYSIS)
| ID | what | where |
|---|---|---|
| X1 | Error anatomy, 15 samples, default setting | `error_anatomy.py` -> `docs/tables/error_anatomy_output.txt` |
| X2 | DTM agreement audit (ISPRS 0.95 vs 1.72 m, USGS 0.23 vs 0.26 m, synthetic absolute) | `validation/audit.py`, `validation/VALIDATION_AUDIT.md` |
| X3 | Density / tile-size sensitivity on real data | `experiments/limits/sensitivity.py` |
| X4 | Runtime and memory | `bench.py`, `experiments/steep_slope/bench_var.py`, `docs/VERIFICATION_REPORT.md` |
