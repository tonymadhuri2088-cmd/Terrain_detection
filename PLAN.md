# Prioritized improvement plan (branch `improve/research-grade`)

Rules: one change at a time; every experiment is recorded in `runs/<id>/` (config + results + decision); identical protocol for every comparison; no tuning on held-out data; a change that does not help is documented and rejected; the baseline (`baseline-v1`, `baseline/`) is never overwritten.

| # | Item | Why | Phase | Accept if |
|---|---|---|---|---|
| 0 | Evaluation framework: leave-one-sample-out AND leave-one-site-out, per-sample P/R/F1, std, confusion matrices, Type I/II, paired tests, bootstrap CI, terrain types, runtime | Everything else is judged by it; fixes the independence problem | 4 | built and reproduces baseline numbers exactly |
| 1 | Robustness: input validation, edge cases, CRS-aware GeoTIFF, LAS validation | Real crashes found | 6, 7 | all edge-case tests pass; no change in baseline labels |
| 2 | A1: leave-self-out terrain estimate | confirmation bias in the agent | 2 | held-out F1 up under both protocols, no worse on more than 5 of 15 samples |
| 3 | A2: slope-adaptive likelihood (sigma grows with local ground slope x point spacing) | steep slopes and breaklines are the weak spot | 2 | same |
| 4 | A3: explicit above/below height thresholds replacing the hard-coded constants | undocumented degrees of freedom | 2 | same, or equal with clearer parameters |
| 5 | Speed: parallel KD-tree queries, reuse neighbour search | cheap, no accuracy change expected | 3 | labels bit-identical, time/memory reported |
| 6 | Expanded error analysis (height, slope, density, discontinuities, terrain type) | explains which errors are fixable | 5 | figures + table |
| 7 | CLI/config file/logging, README, architecture diagram | usability | 6 | `python main.py input.las --out output/` unchanged |
| 8 | Research assessment: novelty, limitations, strongest next experiment | honesty | 8 | written |

Already rejected (documented in `cv/negative_results.md`): local-plane / median terrain, object-ground bias, segment plateau removal, USGS return-number filtering, learned gradient-boosting stage.
Not planned: any deep-learning or LLM component, any change aimed only at raising F1 on the 15 samples.
