# Phase 1 audit (baseline v1, tag `baseline-v1`)

Scope: all 19 Python files (about 750 lines), tests, outputs. Nothing was modified before this audit. Evidence: `runs/bench_baseline.jsonl`, `/tmp/edge.py` results below.

## Architecture
`lasio` (read LAS/LAZ or ISPRS txt) -> `filters.remove_outliers` -> `filters.pmf` (initial ground) -> `filters.icm_refine` (5 rounds: IDW terrain from the 6 nearest ground points -> Gaussian ground likelihood vs flat object prior -> synchronous ICM with Potts term) -> `dtm.build_dtm` (linear TIN + nearest fill) -> `dtm.save_geotiff` / `lasio.write_las` -> `evaluate.metrics`. `main.py` is the CLI. Experiments: `grid_*`, `analyze_cv*`, `rounds_test`, `paired_rounds`, `error_*`, `experiments/`.

## Findings
### 1. Incorrect / questionable code
- **icm_refine: the decision thresholds are not what the parameter names suggest.** Constants `0.5/15` (flat object prior) and `+6.0` (below-terrain penalty) are hard-coded and never ablated. With sigma = 0.2 the effective cut-off is about +0.63 m above the terrain estimate and about -0.94 m below it. sigma is not a tolerance; the constants are researcher degrees of freedom.
- **icm_refine: a ground point is part of its own terrain estimate** (the nearest of the 6 neighbours is itself, weight 4x a 1 m neighbour), which pulls its residual toward 0 (confirmation bias).
- **ICM updates are synchronous (Jacobi), not sequential**; convergence is capped at 6 iterations and never reported.
- **pmf deviates from Zhang 2003:** the height threshold grows with the window size relative to the first window (not consecutive windows) and it compares points, not raster cells, with the opened surface. The 0.947 baseline is for this variant.
- `remove_outliers`: parameter `n_std` is misnamed (threshold = max(30 x MAD, 15 m)); only gross spikes are removed.
- `read_las` returns an all-False reference for a LAS without class 2 (silently scores precision 0 instead of reporting "no reference").
- `save_geotiff` writes no CRS (even when the LAS has one) and no nodata value; `write_las` drops intensity, returns, CRS and truncates to 1 cm scale.
- Unused code: `terrain_est` argument of `icm_refine`, second return of `pmf`; `dtm_compare.py` still uses rounds=3.

### 2. Performance bottlenecks (baseline numbers, 4 cores, `runs/bench_baseline.jsonl`)
| points | outliers | PMF | slope filter | ICM 5 rounds | DTM | peak RSS |
|---|---|---|---|---|---|---|
| 38k (samp11) | 0.06 s | 0.01 s | 0.27 s | 0.25 s | 0.17 s | 214 MB |
| 125k (USGS) | 0.21 s | 0.02 s | 1.71 s | 0.90 s | 0.39 s | 330 MB |
| 500k (synthetic) | 1.25 s | 0.10 s | 7.35 s | 5.75 s | 3.66 s | 444 MB |
The agent itself is not slow. KD-tree queries are single-threaded (`workers` not used), the neighbour query is repeated in `remove_outliers` and `icm_refine`, and the DTM Delaunay triangulation dominates at 500k points.

### 3. Numerical stability / edge cases (observed failures)
Crashes on: empty cloud, 1 point, 5 points (fewer than k+1), all-duplicate points (Qhull error in the DTM), collinear points (Qhull), NaN values, 2-column input. Works on: 20 points, flat plane, very sparse cloud, UTM-size coordinates, an isolated infinite z (removed as an outlier).

### 4. Potential data leakage
- **Prediction code never reads labels.** Reference labels are used only inside `evaluate`, `grid_*`, `analyze_*`.
- **Design-level contamination:** the grids (sigma 0.15/0.2/0.3, rounds 1/3/5, beta 0/0.1) were chosen after looking at all-sample results. Leave-one-sample-out selects *within* the grid, so the reported 0.961 is optimistic by an unknown amount.
- **Within-site dependence:** the 15 samples come from 7 sites (first digit of the sample number: 1x, 2x, 3x, 4x, 5x, 6x, 7x). Samples of the same site share terrain, so leave-one-sample-out is not independent. A leave-one-site-out protocol is stricter and is added in Phase 4.
- The learned-classifier experiment inherits the same issues.

### 5. Reproducibility
No `requirements.txt` (added), no git history (added: external git dir + bundle, because the mounted folder cannot hold a git config), stale outputs in `results/`, experiment scripts with hard-coded paths and no run records (added `runs/`).

### 6. Missing edge-case handling: see section 3, plus no input validation in `main.py` (extension, columns, finite values, minimum point count) and no logging.

### 7. Memory
Peak 444 MB at 500k points; the DTM builds two full-grid interpolations (linear + nearest) at float64. Acceptable for tile-size inputs, not for 10M+ points (would need tiling).

## What the baseline does well
Vectorised, deterministic (no random numbers in the pipeline), fast, leave-self-out of labels at prediction time, explainable, tested against a slow reference.
