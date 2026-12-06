# Experiment log and decisions (branch improve/research-grade)

Protocol for every row: identical 76-configuration grid (4 PMF settings plain + 4 PMF x sigma{0.15,0.2,0.3} x beta{0,0.1} x rounds{1,3,5}), configuration chosen on training samples only, scored on the held-out sample / held-out site. Each variant uses ONE pre-registered setting. Acceptance rule written before the runs: held-out F1 up under both LOSO and LOSO-site AND worse on no more than 5 of 15 samples. Reports: `runs/<id>/report.md`, configs: `runs/<id>/config.json`, raw scores: `runs/<id>/grid.csv`.

| run | change | LOSO F1 | LOSO-site F1 | diff vs baseline (LOSO) | 95% CI | wins/losses | p | decision |
|---|---|---|---|---|---|---|---|---|
| baseline_v1 | baseline agent (reproduces cv_summary2: 0.961; PMF 0.947) | 0.9612 | 0.9615 | - | - | - | - | reference |
| A1_self_exclude | a ground point may not help estimate its own terrain | 0.9526 | 0.9522 | -0.86 | [-1.44, -0.33] | 5/10 | 0.018 | REJECT: significantly worse (self-inclusion acts as a local anchor) |
| A2_adapt_0.5 | slope-adaptive spread, gain 0.5 | 0.9655 | 0.9655 | +0.43 | [-0.14, +1.05] | 9/6 | 0.277 | REJECT (rule): 6 losses, CI includes 0. Shifts errors: Type I 4.0 -> 2.0%, Type II 6.4 -> 10.9%. DTM RMSE vs reference DTM +0.09 m (worse), bias 0.04 -> 0.14 m |
| A2_adapt_1.0 | slope-adaptive spread, gain 1.0 | 0.9567 | 0.9541 | -0.45 | [-1.07, +0.19] | 4/11 | 0.121 | REJECT |
| A3_below_2 / 4 / 10 | below-terrain penalty 2 / 4 / 10 (baseline 6) | 0.9621 / 0.9615 / 0.9611 | 0.9617 / 0.9617 / 0.9614 | +0.09 / +0.03 / -0.01 | within +-0.2 | - | >0.27 | NO EFFECT: constant is irrelevant; left at 6 |

Downstream surface check (runs/dtm_eval_loso.csv, LOSO configs, mean over 15 samples, DTM from predicted ground vs DTM from reference ground, 1 m grid): PMF RMSE 1.72 m / MAE 0.57 m; baseline agent 0.95 m / 0.26 m; A2 0.5: 1.04 m / 0.27 m. Agent vs PMF: better on 10 of 15 samples, p = 0.12 (the mean gap is driven by a few samples with large building errors).

Note: the held-out protocols select within a grid that was designed after seeing all 15 samples (see AUDIT.md section 4), so even LOSO-site F1 is an optimistic estimate; the independent check is the USGS tile (automatic labels) and synthetic scenes.

## Phase 6-7 (software hardening)
- main.py rewritten around pipeline.classify (original kept as runs/main_v1_original.py.txt). pipeline.classify reproduces baseline confusion counts exactly on all 15 ISPRS samples.
- Fixed crashes: empty/<50-point/NaN/duplicate/collinear input, 2-column text, LAS with no class 2 (evaluation skipped), noise classes 7/18 and withheld points dropped, GeoTIFF now has nodata=-9999 and CRS (from LAS or --crs), outputs read back and validated.
- Measured limitation (tests_edge.py::test_very_steep_slope_known_limit): uniform plane slope 0.3 -> recall 1.00; 0.45 -> 0.90; 0.6 (31 deg) -> 0.84 (PMF alone 0.51). Not fixed: no variant tested yet that helps without hurting the ISPRS samples.

## Steep-slope experiments E1-E5 (experiments/steep_slope/REPORT.md)
All seven variants REJECTED under the pre-registered rule; baseline retained. Nearest misses: E5 (convergence; ISPRS LOSO +0.33 F1 but Type II +0.62 and +4.2 pt roof leakage on a low building on a slope) and E1d (damped plane; steep recall 0.99, but samp41 -3.05). Baseline limitations documented: steep planar slopes (uphill edge band) and low flat roofs on slopes (87% roof leakage).

## E6 – conservative adaptive iteration (REJECTED)
Pre-registered in experiments/steep_slope/PREREG_E6.md. Steep recall +0.0856 (same as E5), but G_bigbld_low roof leakage +1.66 pts and ISPRS Type II +0.56 (LOSO) / +0.53 (LOSO-site) exceed the 0.5 limit. ISPRS LOSO F1 +0.18. Runtime 2-5x on slope-heavy tiles. Production five-round baseline retained; no further variants. See experiments/steep_slope/REPORT_E6.md.

## Final research phase (algorithm optimisation closed)
Decision: E1-E6 all rejected; production five-round algorithm unchanged; no E7. Added only non-classification material: validation audit, limitation sensitivity studies, tables and figures, `guard.py` (refuses overwriting protected baseline results; `evalkit.py` and `error_maps.py` call it), `final/verify_all.py` with SHA-256 manifest, `configs/default.json`, and the documentation set indexed in README.md. Test count is 27 (4 + 23); earlier status messages said 26.
