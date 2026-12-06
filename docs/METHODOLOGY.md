# Technical methodology

## 1. Problem
Given an airborne LiDAR point cloud (x, y, z), label each point ground / non-ground and interpolate the ground points to a Digital Terrain Model (DTM). The course component (AD301, AI) is the probabilistic-reasoning layer: ground/non-ground is a hidden label field estimated by a Markov Random Field solved with Iterated Conditional Modes (ICM), alternating with re-estimation of the terrain.

## 2. Pipeline (Fig. 1; code: `pipeline.classify`, `main.py`)
1. **Validation** (`pipeline.validate_points`): drops non-finite rows, requires >= 50 points; reading drops ASPRS noise classes 7 and 18 and withheld points (`lasio.py`).
2. **Outlier removal** (`filters.remove_outliers`): a point is a gross error if its z differs from the median z of its 8 nearest XY neighbours by more than max(30 x MAD, 15 m). Only isolated spikes go; trees and buildings stay. Removed points count as predicted non-ground in scoring.
3. **PMF initialisation** (`filters.pmf`, after Zhang et al. 2003): minimum-elevation raster at 1 m; grey opening with windows of 3, 5, 9, 13, ..., 33 cells; a point is non-ground if it lies above the opened surface by more than dh = 0.3 m + 0.15 x (w - 3) x cell (cap 3 m). Deviations from the paper (threshold relative to the first window, point-vs-raster comparison) are documented in `AUDIT.md`; all baselines use this variant.
4. **Terrain-estimation agent** (`agent.refine`), 5 rounds. In each round:
   - *Terrain estimate*: for every point, inverse-distance average of its 6 nearest current-ground points, weights 1/(d + 0.5 m)^2 (a ground point includes itself; ablation A1 shows removing this is significantly worse).
   - *Residual* r = z - terrain.
   - *Energies*: ground E_g = 0.5 (r / sigma)^2 + ln sigma with sigma = 0.2 m; non-ground E_n = -ln(0.5 / 15) (flat prior), plus 6 when r <= 0 (objects are not below the terrain).
   - *Label field*: Potts coupling beta = 0.1 over the 8 nearest XY neighbours; labels updated by synchronous ICM, up to 6 sweeps (stops early when nothing changes).
   Without the coupling the decision reduces to an interval on r: ground iff -0.94 m <= r <= +0.63 m. The coupling term has no measurable effect (ablation B1); the gain over PMF comes from the re-estimated terrain and the Gaussian height test.
5. **DTM** (`dtm.build_dtm`): ground points deduplicated by XY, linear (Delaunay, TIN-style) interpolation on a 1 m grid, nearest-neighbour fill outside the convex hull; GeoTIFF float32, NoData -9999, CRS from the LAS or `--crs`; classified LAS (class 2 = ground, 1 = other).
6. Outputs: `classified.las`, `dtm.tif`, `result.png`, `report.json` (metrics when reference labels exist, configuration, timings, validation facts), `run.log`.

## 3. Evaluation protocol (`evalkit.py`, `protocols.py`, `evaluate.py`)
- **Data**: the 15 ISPRS Filtertest reference samples (7 sites), a 250 m window of a USGS 3DEP tile (vendor class 2 as labels), synthetic scenes with exact truth.
- **Metrics**: precision, recall, F1 (ground = positive), Type I = ground rejected / ground, Type II = non-ground kept / non-ground, over *all* labelled points.
- **Protocols**: `fixed` (shipped default on all 15 samples; not held out), `LOSO` (configuration chosen by mean F1 on the other 14 samples, scored on the held-out one), `LOSO-site` (the other 6 sites; stricter because samples of one site share terrain and sensor). The grid has 76 configurations (4 PMF settings x {plain, sigma 0.15/0.2/0.3 x beta 0/0.1 x rounds 1/3/5}).
- **Comparison statistics**: paired per-sample difference with bootstrap 95 % CI (10,000 resamples) and Wilcoxon signed-rank p.
- **Experiment rule**: each variant has one pre-registered setting, an acceptance rule written before the run, fresh synthetic seeds, and is recorded in `runs/DECISIONS.md` regardless of outcome.

## 4. Design decisions and their evidence
| decision | evidence |
|---|---|
| Terrain by IDW of 6 neighbours, not planes or medians | N1-N3 and E1b-E1d: planes fix steep slopes but leak roofs or break samples (REGISTRY) |
| Keep self in the terrain estimate | A1: removing it is significantly worse (-0.86 F1) |
| Five rounds | Plateau on ISPRS (95.21 / 95.42 / 95.46 for 1 / 3 / 5); E5/E6 rejected (LIMITATIONS 2) |
| sigma 0.2, beta 0.1 | sigma 0.3 is worse (95.11 vs 95.49); beta irrelevant |
| Below-terrain penalty 6 | A3: no effect |
| Height-only features | N5, N6: adding returns or learned features did not help held-out |
