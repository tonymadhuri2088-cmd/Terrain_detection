# Terrain (DTM) Extraction from LiDAR — AD301 project

Pipeline: LAS/LAZ -> outlier removal -> ground filtering -> DTM (GeoTIFF) -> evaluation.

| file | what it does |
|---|---|
| `lasio.py` | read/write LAS (class 2 = ground) |
| `filters.py` | outlier removal, **PMF** (Zhang 2003), **slope filter** (Vosselman 2000), **MRF + ICM refinement** (probabilistic reasoning) |
| `dtm.py` | TIN-style linear interpolation of ground points to a grid, GeoTIFF export |
| `evaluate.py` | precision, recall, F1, Type I/II error |
| `synth.py` | synthetic scene with known ground truth (terrain + buildings + trees + outliers) |
| `main.py` | runs everything and compares methods |

Run: `python main.py` (synthetic) or `python main.py your_tile.las` (real data from OpenTopography / USGS 3DEP).
Real data without class-2 labels: metrics are skipped, only timing/DTM are produced.

## AI-syllabus component
Ground/non-ground is modelled as a hidden label field (Markov Random Field): Gaussian likelihood on height above
estimated terrain + Potts smoothness over k nearest neighbours, solved by Iterated Conditional Modes.

## Using the ISPRS Filtertest data
Download `reference.zip` and one or more site ZIPs (e.g. csite1_orig.zip) from
https://www.utwente.nl/en/itc/isprs/wgIII-3/filtertest/ and unzip. The reference file has `X Y Z label` (0 = ground, 1 = non-ground):

    python main.py path/to/reference_file.txt --cell 1.5 --slope 0.2

`--cell`, `--slope`, `--max-window` are the main parameters to tune per site (steep city/forest sites need a larger slope).

## Running everything
`python run_all.py` runs all 15 ISPRS reference samples (default and tuned settings) and writes
`results/summary.md`, `results/summary.csv`, `results/f1_chart.png`. Scoring covers every labelled point
(outliers removed in preprocessing count as predicted non-ground).
Single sample: `python main.py data/reference/samp12.txt --cell 1.5 --slope 0.2 --max-slope 0.7 --out results/samp12`.

## Outputs for every sample
`results/tuned/<sample>/` holds `result.png` (raw points, ground/non-ground map, DTM), `dtm.tif` (GeoTIFF) and
`classified.las` for all 15 ISPRS samples, made with: `--cell 1.0 --max-window 33 --slope 0.15 --max-slope 1.0`
(the settings that gave the best mean F1 for PMF+MRF and the slope filter).

## Real USGS 3DEP tile (final DTM demo)
Tile: USGS_LPC_CA_NoCAL_3DEP_Supp_Funding_2018_D18_w2278n1955.laz (San Francisco, 2018 collection, 4.2 M points; free from rockyweb.usgs.gov / The National Map).
Needs `pip install "laspy[lazrs]"` to read LAZ.

    python prepare_usgs.py data/usgs/<tile>.laz data/usgs/tile_crop.las      # 250 m window, <= 2 pts/m2, USGS class 2 = ground
    python main.py data/usgs/tile_crop.las --cell 1.0 --slope 0.15 --max-slope 1.0 --out results/usgs_tile
    python dtm_compare.py data/usgs/tile_crop.las                            # DTM vs USGS-ground DTM

Result: point-level F1 is only ~0.84 (USGS labels are algorithmic and conservative in dense forest, so our precision is ~0.74),
but the terrain surface agrees with the USGS-ground DTM: RMSE PMF 0.26 m, Slope 0.47 m, PMF+MRF 0.23 m (median difference ~2 cm).

## Fair evaluation, ablation and MRF update (latest)
Scripts: `grid_scores.py` (scores 107 settings x 15 samples -> `cv/grid_all.csv`), `analyze_cv.py` (leave-one-out, ablation, error rates ->
`cv/cv_summary.md`, `cv/ablation.png`), `rounds_test.py`, `paired_rounds.py`. Final outputs for every sample + the USGS tile: `results/final/<sample>/`.

Findings (honest):
- Held-out (leave-one-sample-out) mean F1: PMF 0.947, PMF+MRF(v1: sigma 0.3, beta 0.6, 1 round) 0.946, slope filter 0.904. So the earlier "MRF is clearly better" came from comparing against untuned PMF.
- Ablation: the neighbour (Potts/MRF) term adds nothing measurable (beta = 0 is as good as beta > 0; large beta hurts). The gain over plain PMF comes from re-estimating the terrain from the ground points and a Gaussian height test (sigma 0.2): 0.942 -> 0.954 at fixed PMF settings.
- Re-estimating the terrain over several rounds helps further: rounds 1/2/3 = 0.954 / 0.958 / 0.960 mean F1; 3 rounds beats plain PMF on 13 of 15 samples. New defaults in `main.py`: `--sigma 0.2 --beta 0.1 --rounds 3`. (sigma chosen from a small grid on all samples; the rounds gain is not yet leave-one-out validated.)
- ISPRS error rates (held-out): PMF type I 5.3% / type II 9.4% / total 6.5%; slope filter 7.6% / 23.4% / 11.5%.
- USGS forest tile: precision stays ~0.74 for all methods and rounds; the DTM still matches the USGS-ground DTM (RMSE 0.23 m with PMF+MRF).

## Final improvement round (multi-round MRF, speed-up, error maps, tests)

- **Multi-round MRF** (`--rounds 5`, default): terrain is re-estimated from the newly labelled ground between ICM rounds. Leave-one-sample-out (held-out) mean F1: plain PMF 0.947, old single-round MRF 0.946, **multi-round MRF 0.961** (+1.46 points, better on 10 of 15 samples, Wilcoxon p = 0.026). Held-out ISPRS errors, PMF -> new MRF: Type I 5.3% -> 4.0%, Type II 9.4% -> 6.4%, total 6.5% -> 4.9%. Details: `cv/cv_summary2.md`, `cv/grid2_all.csv` (made by `grid_rounds.py` + `analyze_cv2.py`).
- The Potts neighbour term (beta) adds nothing measurable; the gain comes from the re-estimated terrain.
- **Slope filter** is now vectorised (`cKDTree.sparse_distance_matrix`); output identical, about 3.5-8x faster.
- **Error maps**: `error_maps.py` -> `results/final/error_maps.png`. Weak spots: very large buildings kept as ground (samp11) and steep embankments / breaklines removed (samp53).
- **Tests**: `python tests.py` (4 tests, all pass).
- USGS tile: precision stays about 0.74 against USGS class labels (their class 2 differs from ours), but the DTM RMSE against the USGS-ground DTM is 0.23 m.
- `results/final/` was regenerated with the 5-round defaults.

### Things tried that did not help
Local-plane terrain, median terrain and an object/ground bias in the MRF were all tested (see `cv/negative_results.md`): none beat the simple IDW terrain (0.9626). The MRF is on a plateau, so the code was left simple.

### Where the remaining errors come from
`error_anatomy.py` shows that about 62% of the objects still kept as ground are less than 1 m above the real terrain, and 87% of the wrongly removed ground is within 0.2 m of it. A segment-level plateau filter (`experiments/`) did not help either. The result is close to what height-based filtering can reach; details in `cv/negative_results.md`.

### More ideas tested and rejected
Multi-return information (USGS tile) and a learned gradient-boosting refinement on top of the MRF (leave-one-sample-out) were also tried; neither beat the current agent (see `cv/negative_results.md`; code in `experiments/`). A short summary table of everything tried is a good "limitations / future work" section for the report.
