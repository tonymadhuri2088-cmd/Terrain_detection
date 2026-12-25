# Terrain (DTM) extraction from airborne LiDAR

AD301 AI course project 30. Input: an airborne LiDAR point cloud (LAS/LAZ or text `x y z`). Output: a ground / non-ground classification, a classified LAS file and a 1 m bare-earth DTM (GeoTIFF), with a metrics report.


**Team:** Tony Madhuri (AD24B1012), Aravind Reddy, Krrish Shandilya, Vineet Sinha.
**Live demo:** https://terrain-dtm-lidar-ad301.streamlit.app/ (free hosting; if it is asleep, press the wake-up button and wait a minute). Run it locally with `pip install streamlit` then `python -m streamlit run demo_app.py`.
**Release:** `v1.0-final` (frozen submission version; the algorithm is unchanged since `baseline-v1`).

**Method.** (1) outlier removal, (2) progressive morphological filter (PMF) for an initial ground estimate, (3) a five-round terrain-estimation agent: estimate the terrain under each point from the current ground points (inverse-distance weighting), score each point with a Gaussian ground model against a flat object prior plus a Potts neighbour term, solve by iterated conditional modes, repeat, (4) Delaunay interpolation of the ground points to a DTM. Details: `docs/METHODOLOGY.md`.

## Headline results (honest version)
| | PMF | proposed |
|---|---|---|
| F1, 15 ISPRS samples, leave-one-sample-out | 94.66 % | **96.12 %** (+1.46, 95 % CI [+0.36, +2.78], 10 of 15 samples better, Wilcoxon p = 0.026) |
| Type I / Type II (LOSO) | 5.32 / 9.38 % | 4.01 / 6.41 % |
| leave-one-site-out F1 | - | 96.15 % |
| DTM RMSE vs DTM from reference ground, ISPRS (mean of samples) | 1.72 m | 0.95 m (driven by 3 samples; 0.91 vs 0.89 m without them) |
| USGS 250 m window, same measure | 0.256 m | 0.231 m |
| synthetic city, RMSE vs true terrain | 0.64 m | 0.04 m |

Read these with the caveats below: DTM numbers are **agreement with a DTM interpolated from labelled ground, not absolute terrain accuracy**; the configuration grid was designed after seeing all samples, so held-out F1 is optimistic by an unknown amount; there are only 15 samples at 7 sites. Full numbers: `docs/RESULTS_REPORT.md`.

## Figures
![Architecture](docs/figures/fig01_architecture.png)
*Fig. 1: pipeline and the five-round terrain-estimation agent.*

![PMF vs proposed](docs/figures/fig02_pmf_vs_proposed.png)
*Fig. 2: PMF versus the proposed agent on the same tile.*

![DTM comparison](docs/figures/fig03_dtm_comparison.png)
*Fig. 3: DTMs from PMF and the agent against the DTM from reference ground.*

![Type I / II](docs/figures/fig05_type1_type2.png)
*Fig. 5: Type I and Type II error, PMF versus agent (held-out).*

![Per-sample F1](docs/figures/fig06_per_sample_f1.png)
*Fig. 6: per-sample held-out F1, 15 ISPRS samples.*

![Steep slope](docs/figures/fig07_steep_slope_diagnosis.png)
*Fig. 7: steep-slope limitation (uphill band lost).*

![E5/E6 trade-off](docs/figures/fig08_e5_e6_tradeoff.png)
*Fig. 8: why more iterations (E5/E6) were rejected.*

Error maps: `docs/figures/fig04_error_maps.png`. All captions: `docs/FIGURE_CAPTIONS.md`. References: `docs/REFERENCES.md`.

![Method comparison](docs/figures/fig09_method_comparison.png)
*Fig. 9: held-out comparison with the slope filter and tuned PMF.*

![Paired per-sample change](docs/figures/fig10_paired_per_sample.png)
*Fig. 10: per-sample gains and losses with the paired bootstrap interval.*

![Ablation](docs/figures/fig11_ablation.png)
*Fig. 11: ablation. Re-estimating the terrain gives the gain; the neighbour term adds nothing.*

![Runtime and memory](docs/figures/fig12_runtime_memory.png)
*Fig. 12: run time and peak memory on 4 CPU cores.*

## Quick start
```bash
python3.10 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
export PYTHONPATH=.
python main.py --out out/demo --seed 0                        # synthetic demo, no data needed
python main.py data/reference/samp11.txt --out out/samp11     # ISPRS sample with scoring
python main.py tile.las --crs EPSG:6350 --out out/tile        # your own tile
python tests.py && python tests_edge.py                       # 27 tests
```
**Interactive demo (Windows, one click):** double-click `run_demo.bat` (runs `preflight.py`, then opens the app at http://localhost:8501). Or `pip install -r requirements-demo.txt` and `python -m streamlit run demo_app.py`. Tabs: classification, error map, DTM, "Why 5 rounds?" (F1 for 1 to 8 rounds) and downloads. Shot list for a recording: `submission/DEMO_VIDEO_SCRIPT.md`.

Outputs in `--out`: `classified.las` (class 2 = ground), `dtm.tif` (NoData -9999), `report.json`, `result.png`, `run.log`. Datasets and every other command: `docs/REPRODUCIBILITY.md`.

## Limitations (summary; details and evidence in `docs/LIMITATIONS.md`)
1. **Uphill boundary recall loss on steep planar terrain**: recall 1.00 up to slope 0.3, 0.84 at 0.6; a band at the uphill edge is lost, worse on small tiles (0.68 at 30 m, 0.95 at 200 m for slope 0.6).
2. **Iterations versus low-roof leakage**: the boundary regrows about 1 m per round, so more rounds fix slopes but let ground labels climb onto low roofs.
3. **Low roofs below PMF's height tolerance** are accepted by the initial filter and can be reinforced.
4. **Near-ground Type I / II ambiguity**: 62.8 % of remaining Type II objects are under 1 m high.
5. **Sensitivity to point density and tile size** (measured on real data in `experiments/limits/results/`).
6. **Height-only classification**: returns, gradient boosting and segment features gave no gain (`cv/negative_results.md`).
7. Validation limits: DTM RMSE is agreement not accuracy; the USGS crop has no embedded CRS; small benchmark.

**Why five rounds, not E5/E6?** Five is the retained operating point: F1 is flat after about three rounds, and the two variants that iterate further (E5 convergence, E6 adaptive stop) gained at most +0.33 / +0.18 F1 but raised Type II by +0.62 / +0.56 points, over the pre-registered +0.5 limit, and E6 still leaked onto a low roof by 1.66 points. Neither passed, so production is unchanged.

## Experiment status
Production (tag `baseline-v1`) = accepted. A1-A3, E1-E6 and the learned/height-feature negative results = rejected, all kept and documented with seeds and commands in `docs/EXPERIMENT_REGISTRY.md`. The optimisation phase is closed; no further variants are planned.

## Repository map
| path | content |
|---|---|
| `main.py`, `pipeline.py`, `filters.py`, `agent.py`, `dtm.py`, `lasio.py`, `evaluate.py`, `synth.py` | production code (unchanged since the baseline commit) |
| `evalkit.py`, `protocols.py`, `guard.py` | benchmark grid, protocols, write guard for protected baseline results |
| `tests.py`, `tests_edge.py` | 27 tests |
| `configs/default.json` | default configuration |
| `experiments/` | steep-slope E1-E6 and limitation sensitivity studies |
| `validation/` | independent DTM validation audit (`VALIDATION_AUDIT.md`) |
| `final/` | tables, figures, verification scripts, integrity manifest |
| `runs/` | archived runs (`baseline_v1` protected), `DECISIONS.md` |
| `docs/` | documentation, `figures/`, `tables/` |

## Documentation index
`docs/METHODOLOGY.md` method | `docs/RESULTS_REPORT.md` results | `docs/LIMITATIONS.md` limitations | `docs/EXPERIMENT_REGISTRY.md` all experiments | `validation/VALIDATION_AUDIT.md` validation review | `docs/REPRODUCIBILITY.md` how to reproduce | `docs/VERIFICATION_REPORT.md` final verification | `docs/VIVA_PREPARATION.md` viva | `docs/FIGURE_CAPTIONS.md` and `docs/figures/` eight figures | `docs/REFERENCES.md` citations | `submission/` course showcase (info sheet, presentation and demo guide) | `docs/archive/README_history.md` earlier README.
