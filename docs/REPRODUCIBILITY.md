# Reproducibility guide

Everything below was executed in this form on Linux (Ubuntu 22.04 kernel 6.8), 4 cores, 3.9 GB RAM, Python 3.10.12. The last full run is documented in `docs/VERIFICATION_REPORT.md`. Production classification is deterministic (no random numbers); results do not depend on the number of CPU threads.

## 1. Environment
```bash
cd lidar_dtm
python3.10 -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
export PYTHONPATH=.                                         # Windows PowerShell: $env:PYTHONPATH="."
```
Pinned dependencies (`requirements.txt`): numpy 2.2.6, scipy 1.15.3, laspy 2.7.0, lazrs 0.9.0 (LAZ), rasterio 1.4.4 (GeoTIFF), matplotlib 3.10.9, pandas 2.3.3, scikit-learn 1.7.2 (only the rejected learned-refinement experiment), tabulate 0.10.0 (markdown tables). Other versions may work but numbers were only verified with these. Experiments that use parallel workers expect `fork` (Linux/macOS); on Windows run them under WSL.

## 2. Datasets
| data | where it goes | how |
|---|---|---|
| ISPRS Filtertest reference samples (15 files `samp11.txt` ... `samp71.txt`, columns `X Y Z label`, 0 = ground, 1 = non-ground) | `data/reference/` | download `reference.zip` from the ISPRS WG III/3 filter-test page (https://www.utwente.nl/en/itc/isprs/wgIII-3/filtertest/, as in the original README; the link was not re-checked in this session) and unzip. Sites are the first digit of the sample number. |
| USGS 3DEP tile `USGS_LPC_CA_NoCAL_3DEP_Supp_Funding_2018_D18_w2278n1955.laz` (San Francisco, 2018; EPSG:6350 + NAVD88, metres) | `data/usgs/` | free download from rockyweb.usgs.gov / The National Map (as in the original README). |
| USGS analysis window | `data/usgs/tile_crop.las` | `python prepare_usgs.py data/usgs/<tile>.laz data/usgs/tile_crop.las` (250 m window with most relief, noise classes 7 and 18 dropped, random thinning to 2 pts/m^2, `default_rng(0)`). The file does not carry the CRS; pass `--crs EPSG:6350` when you want a georeferenced GeoTIFF. |
| Synthetic scenes | generated | `synth.py`, `experiments/steep_slope/scenes.py`; seeds in `docs/EXPERIMENT_REGISTRY.md`. |

## 3. Configuration
Defaults live in `pipeline.Config`; the same values are in `configs/default.json`. Any field can be overridden by `--config file.json` and then by flags.
```json
{"cell": 1.0, "max_window": 33.0, "pmf_slope": 0.15, "sigma": 0.2, "beta": 0.1, "rounds": 5, "neighbours": 8, "min_points": 50, "workers": -1,
 "self_exclude": false, "adapt_gain": 0.0, "below_pen": 6.0}
```
(`self_exclude`, `adapt_gain`, `below_pen` are the A1-A3 experiment switches; their defaults reproduce the baseline bit for bit.) Experiment configurations: `runs/<id>/config.json`; pre-registered rules: `experiments/steep_slope/PREREG*.md`.

## 4. Run the pipeline
```bash
python main.py data/reference/samp11.txt --out out/samp11                          # ISPRS sample, scored
python main.py data/usgs/tile_crop.las --crs EPSG:6350 --out out/usgs              # real tile, georeferenced DTM
python main.py my_tile.las --out out/mine --cell 1.0 --rounds 5                   # your own data
python main.py --out out/demo --seed 0                                            # synthetic demo
```
Expected: samp11 F1 0.9146 (precision/recall in `report.json`), USGS window F1 0.8484, synthetic demo F1 about 1.0000 and DTM RMSE vs true terrain 0.037 m. Exit codes: 0 success, 2 bad input or configuration (one-line message), 1 unexpected error (traceback in `run.log`).

## 5. Reproduce the benchmark and the main result
```bash
python evalkit.py my_baseline_check                  # 76 configurations x 15 samples = 1140 rows, about 50 s on 4 cores -> runs/my_baseline_check/grid.csv
python protocols.py my_baseline_check                # development / fixed / LOSO / LOSO-site tables -> runs/my_baseline_check/report.md
python final/make_tables.py                          # all tables in docs/tables/
```
`grid.csv` must equal `runs/baseline_v1/grid.csv` in the columns tp, fp, fn, tn (verified: 1140/1140 identical). Run ids `baseline_v1` and anything under `results/final/` are protected: `guard.py` refuses to overwrite them.
Experiments: see the "reproduce" column of `docs/EXPERIMENT_REGISTRY.md`. Typical:
```bash
python evalkit.py A1_rerun self_exclude=True                             # A-series
python -m experiments.steep_slope.run_isprs E5 0 1                       # ISPRS leg of E5 (parts: <part> <parts>)
SEED0=100 python -m experiments.steep_slope.run_synth E5 all             # synthetic leg, judging seeds 100-109 (E6: SEED0=200)
python -m experiments.steep_slope.report                                 # comparison table E1-E5
SEED0=200 python -m experiments.steep_slope.e6_rounds                    # E6 per-round tables
PYTHONPATH=. python validation/audit.py usgs|isprs|synth                 # DTM validation audit
PYTHONPATH=. python experiments/limits/sensitivity.py density|size|steep|isprs_density|isprs_tile
```
Long steps may exceed shell time limits in constrained environments; the ISPRS legs accept `<part> <parts>` to split the 15 samples.

## 6. Tests and verification
```bash
python tests.py && python tests_edge.py              # 4 + 23 = 27 tests, about 20 s
python final/verify_all.py integrity|tests|baseline|counts|cli|isolation   # then: report -> docs/VERIFICATION_REPORT.md
python final/make_figures.py all                     # docs/figures/fig01..fig08 (png + pdf)
```
`final/PROTECTED.sha256` lists SHA-256 hashes of the production code and archived baseline results; `integrity` also checks `git diff e35c29a` of the production files is empty.

## 7. Interpreting the outputs
- `classified.las`: all input points; ASPRS class 2 = ground, 1 = everything else. Noise classes 7/18 and withheld points of the input are dropped, so counts may be smaller than the input.
- `dtm.tif`: float32, one band, cell size `--cell` (1 m), north-up, NoData = -9999 (not produced inside the data extent; cells outside the ground convex hull are nearest-neighbour filled, so treat the outer ~5 m of a tile as extrapolated), CRS from the LAS or `--crs`, tags: interpolation method.
- `report.json`: `metrics` only when the input had reference labels (precision, recall, F1, Type I = ground rejected / ground, Type II = non-ground kept / non-ground, total error); `info` (point counts, outliers removed, per-stage seconds, full configuration); `dtm` and `las` self-validation facts; `comparison` with `--compare` (PMF and slope filter).
- `result.png`: raw points, classification, DTM.
- Metrics are over all labelled points; points removed as outliers count as predicted non-ground. DTM RMSE values are agreement with a DTM interpolated from labelled ground, never absolute accuracy (`validation/VALIDATION_AUDIT.md`).

## 8. Random seeds
Listed in `docs/EXPERIMENT_REGISTRY.md` ("Seeds"). Fresh seed ranges were used for every judging run (100-109, 200-209); development used separate ranges (0-9, 300-309) so that no variant was tuned on its own judging data.
