# Things tried that did NOT improve the filter (mean F1 over all 15 ISPRS samples, PMF + MRF, sigma 0.2, beta 0.1, 5 rounds)

| Variant | Mean F1 | Verdict |
|---|---|---|
| Baseline: IDW terrain from 6 nearest ground points | 0.9626 | kept |
| Local plane fit (8 nearest ground points) instead of IDW average | 0.9612 | worse (more ground wrongly removed: Type I 3.6% -> 4.0%) |
| Local plane fit (12 points) | 0.9592 | worse |
| Median of 6 nearest ground heights | 0.9574 | worse |
| Bias towards "object" (-1.0) | 0.9629 | same within noise |
| Bias towards "ground" (+1, +2) | 0.9618 / 0.9609 | same or worse (fewer Type I but more Type II) |

Conclusion: the MRF settings are on a plateau (~0.96). The remaining errors sit in hard scenes (huge buildings, steep breaklines),
which would need a different kind of information (e.g. building footprints / point-cloud segments), not more tuning of this model.
The experiment code is kept in `negative_results_test.py` (needs a terrain/bias option that was removed from filters.py to keep it simple).

## Segment-level plateau removal (experiments/segments.py, experiments/seg_test.py)
Idea: after the point-wise MRF, remove whole "ground" patches (raster cells joined by gentle slope) whose edge is a cliff above the surrounding ground (big flat roofs).
- Version 1 (patch median higher than the ring median): F1 0.9626 -> 0.9322. It removed whole hillsides, because a patch on a slope is naturally higher than the ground downhill.
- Version 2 (cliff on >= 70-90% of the patch edge): F1 0.9626 -> 0.9623-0.9626. Safe, but changes almost nothing: the remaining big objects are not isolated cliff-edged patches.
Not added to the pipeline.

## Anatomy of the remaining errors (error_anatomy.py, all 15 samples, final settings)
- Objects wrongly kept as ground (Type II, 7,670 points): 15% are < 0.2 m above the true ground, 20% 0.2-0.5 m, 28% 0.5-1 m (low bushes, kerbs, car bumpers); only 12% are 1-2 m, 14% 2-5 m and 12% > 5 m.
  So about 62% of the remaining Type II error sits within 1 m of the real terrain, where a height-based method cannot tell object from ground.
- Ground wrongly removed (Type I, 10,306 points): 87% lie within 0.2 m of the true terrain (noise-level boundary decisions), 95% within 0.5 m.
Conclusion: the filter is close to the limit of what height information alone can do; the ~0.96 plateau is a property of the data and labels, not just of the tuning.

## Using the USGS multi-return information (experiments/returns_test.py)
In the USGS tile, first and middle returns of multi-return pulses are never labelled ground (0%); only 48% of last returns of multi-return pulses are. Restricting the filter to last/single returns:
PMF+MRF F1 0.848 -> 0.831, DTM RMSE 0.231 m -> 0.288 m. Worse: it thins the cloud and the remaining last returns still include much low vegetation. (The USGS labels use the same rule, so this comparison is partly circular anyway.) Not added.

## Learned refinement on top of the MRF agent (experiments/features.py, learned_loo.py, learned_thr.py)
Gradient boosting (scikit-learn HistGradientBoosting, 16 per-point features: height above terrain at several scales, local roughness, planarity, normal direction, neighbour label fractions, ...), trained on 14 samples and tested on the 15th (leave-one-sample-out):
| Variant | held-out mean F1 | Type I | Type II | total |
|---|---|---|---|---|
| MRF agent only (current) | 0.9626 | 3.6% | 6.9% | 4.7% |
| + learned stage, threshold 0.5 | 0.9587 | 3.1% | 10.9% | 5.0% |
| + learned stage, threshold 0.7 | 0.9583 | 4.7% | 6.8% | 5.0% |
| learned from shape features only (no MRF / PMF input) | 0.9084 | 7.7% | 18.5% | 10.4% |
It helps on slope / breakline samples (samp52 +1.0, samp53 +0.9, samp31 +0.9 at threshold 0.7) but loses on others (samp54 -4.7, samp11 -2.6), so there is no net gain (mean -0.4 points, wins 7-9 of 15, p > 0.3). With only 15 scenes of very different terrain, a trained model does not generalise better than the physically motivated agent. Not added.
