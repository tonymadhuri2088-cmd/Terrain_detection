# Leave-one-sample-out validation with re-estimation rounds (15 ISPRS samples)

Settings are chosen on the other 14 samples, then scored on the held-out one.

| Method | Held-out mean F1 | Type I | Type II | Total error | beats plain PMF on |
|---|---|---|---|---|---|
| Plain PMF (best of 4 settings) | **0.947** | 5.3% | 9.4% | 6.5% | - |
| MRF, 1 round (earlier version) | **0.946** | 5.2% | 9.1% | 6.7% | 6 of 15 |
| MRF, 1/3/5 rounds (new) | **0.961** | 4.0% | 6.4% | 4.9% | 10 of 15 |

New MRF minus plain PMF, held-out: mean +1.46 F1 points (min -1.6, max +6.8); Wilcoxon signed-rank p = 0.026 (15 samples, treat as a rough guide).
New MRF (rounds allowed) minus 1-round MRF: mean +1.55 points.

Best / worst held-out gains over plain PMF: samp41 (+6.8), samp22 (+6.7), samp11 (+2.9) / samp53 (-1.6), samp52 (-0.6), samp71 (-0.5)

Settings chosen per fold (MRF new): `cell=1.0;window=33.0;pslope=0.15;sigma=0.2;beta=0.1;rounds=5` x10; `cell=1.0;window=33.0;pslope=0.15;sigma=0.15;beta=0.0;rounds=5` x5

## Effect of each setting (mean F1 over all 15 samples, averaging over the other settings)

- rounds: 1 → 0.952, 3 → 0.954, 5 → 0.955
- sigma: 0.15 → 0.955, 0.2 → 0.955, 0.3 → 0.951
- beta: 0 → 0.954, 0.1 → 0.954
- plain PMF (average of its 4 settings): 0.944