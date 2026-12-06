# Figure captions (figures: `docs/figures/*.png`, vector copies `*.pdf`; regenerate with `PYTHONPATH=. python final/make_figures.py all`)
Conventions: lengths in metres; error rates and F1 in %; PMF grey, proposed agent blue, E5 orange, E6 green. Error maps: light grey = ground kept, green = non-ground rejected (both correct), red = ground wrongly rejected (Type I), blue = object wrongly kept as ground (Type II). Coordinates are offsets from the south-west corner of each tile.

**Fig. 1 System architecture.** LAS/LAZ or ISPRS text input is validated, outliers are removed, PMF gives the initial ground labels, and the agent repeats terrain estimation (IDW of 6 nearest ground points), residual-based Gaussian/flat-prior energies and ICM labelling for five rounds. Ground points are interpolated to a 1 m DTM; reference labels are used only by the separate evaluation stage.
**Fig. 2 PMF versus the proposed classification.** ISPRS samp41 and samp22 (production default settings, not the held-out tuned settings, so the percentages differ from Fig. 6). Left: raw points coloured by height. Centre/right: error maps for PMF alone and PMF + agent. The agent recovers the large Type I areas of PMF (samp41 19.9 -> 7.0 %) and shifts some error to Type II in samp22 (2.9 -> 6.3 %), where it still improves F1 (94.9 -> 97.5 %).
**Fig. 3 DTM comparison.** 1 m DTM from the reference-ground points (left) and the difference to the DTMs built from PMF and from the proposed ground (centre, right); ISPRS samp41 (top, +/-3 m scale) and the USGS 250 m window (bottom, +/-1 m scale). The reference is itself interpolated from labelled ground, so differences measure agreement with the labels, not absolute terrain error. RMSE excludes a 5 m border. Production default settings.
**Fig. 4 Error maps of the proposed method.** samp11 (very large buildings kept as ground), samp53 (steep embankment rejected as non-ground) and the USGS forest window (Type II against vendor labels in dense vegetation). Production defaults.
**Fig. 5 Type I and Type II.** Held-out (LOSO) mean of 15 ISPRS samples for PMF, the proposed method, and three experiments. E5 and E6 lower Type I but raise Type II above the pre-registered limit (production + 0.5 point, dashed).
**Fig. 6 Per-sample F1.** Held-out F1 per ISPRS sample, PMF versus the proposed method; labels give the difference in F1 points. The proposed method is better on 10 of 15 samples (mean +1.46 points, 95 % bootstrap CI [+0.36, +2.78], Wilcoxon p = 0.026) and worse on samp53 (-1.65), samp52, samp71, samp61, samp31.
**Fig. 7 Steep-slope diagnosis.** (a) Cross-section of a 0.6 slope: the terrain estimate stops following the ground at the uphill edge and the rejected ground (red) lies above it. (b) Recall versus slope. (c) Recall per iteration (10 seeds, mean +/- sd). (d) The loss is a band at the uphill tile edge that shrinks about 1 m per round. (e) Larger tiles lose a smaller share. (f) Point density has a smaller effect than slope.
**Fig. 8 E5/E6 trade-off.** (a) Extra rounds recover steep-slope ground (Type I falls from 16 % at round 5 to 0 % by round 25). (b) The same rounds let ground labels spread over a low roof on a slope (Type II 87 % at round 5, 91 % at convergence); E6's stop (green) removes part of this. (c) Steep-slope recall gain against the held-out Type II change for every steep-slope variant; none gains recall without crossing a pre-registered limit.


## Fig. 9 - held-out method comparison
Mean F1, Type I, Type II and total error over the 15 ISPRS samples, leave-one-sample-out. Slope filter (Vosselman 2000) from `cv/cv_summary.md`; PMF and agent from `docs/tables/per_sample_loso_baseline.csv`. Rates in %.

## Fig. 10 - paired per-sample change
Left: held-out F1 of PMF (grey) and the agent (blue) per sample; the line is green for a gain and red for a loss. Right: F1 change per sample, mean (dashed) and 95 % bootstrap interval (shaded); 10 wins, 5 losses, Wilcoxon p = 0.026.

## Fig. 11 - ablation
Mean F1 over 15 samples with the other settings averaged (`docs/tables/ablation_marginals.csv`); dashed line is plain PMF. Rounds help, sigma 0.3 hurts, beta has no effect.

## Fig. 12 - runtime and memory
Total pipeline time (outlier filter, PMF, agent, DTM) and peak memory on 4 cores from `runs/bench_baseline.jsonl` and `final/verification/bench_final.jsonl`. Wall-clock differs by up to about 2x between sessions on the shared VM; use as order of magnitude. Script: `final/make_figures_extra.py`.
