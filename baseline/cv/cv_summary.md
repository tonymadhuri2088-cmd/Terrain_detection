# Fair evaluation on 15 ISPRS samples

## 1. Mean F1 (and ISPRS error rates) under three protocols

| Method | Fixed default settings | Best settings tuned on ALL 15 (optimistic) | **Held-out (leave-one-out)** | Type I error | Type II error | Total error |
|---|---|---|---|---|---|---|
| PMF | 0.925 | 0.947 | **0.947** | 5.3% | 9.4% | 6.5% |
| Slope | 0.869 | 0.912 | **0.904** | 7.6% | 23.4% | 11.5% |
| PMF+MRF | 0.944 | 0.954 | **0.946** | 5.2% | 9.1% | 6.7% |

Held-out = each sample is scored with settings chosen WITHOUT looking at it, so it is the honest number. Error rates are the held-out averages. Type I = ground points wrongly removed; Type II = object points wrongly kept as ground; total = all wrong points / all points.

## 2. Does the MRF step help? (held-out, per sample)

- PMF+MRF beats plain PMF on **6 of 15** samples; mean gain -0.08 F1 points (range -1.9 to +1.6).
- PMF+MRF beats the slope filter on 12 of 15 samples; mean gain +4.23 points.
- Biggest MRF gains: samp11 (+1.6), samp21 (+1.3), samp51 (+1.1). Biggest losses: samp52 (-0.9), samp71 (-1.5), samp53 (-1.9).

Settings picked in each fold (how stable the learned settings are):

- PMF: `cell=1.0;window=20.0;pslope=0.3` x15
- PMF+MRF: `cell=1.0;window=33.0;pslope=0.15;sigma=0.2;beta=0.0` x11; `cell=1.0;window=20.0;pslope=0.15;sigma=0.2;beta=0.0` x3; `cell=1.0;window=33.0;pslope=0.3;sigma=0.2;beta=0.0` x1
- Slope: `max_slope=1.0` x13; `max_slope=0.7` x2

## 3. Ablation of the MRF (PMF part fixed at `cell=1.0;window=33.0;pslope=0.15`, mean F1 over all 15 samples)

Plain PMF with the same PMF settings and no MRF: **0.942**

| sigma \ beta (neighbour strength) | 0 | 0.3 | 0.6 | 1 |
|---|---|---|---|---|
| 0.2 | 0.954 | 0.954 | 0.953 | 0.950 |
| 0.3 | 0.953 | 0.951 | 0.950 | 0.946 |
| 0.5 | 0.946 | 0.944 | 0.943 | 0.940 |

- beta = 0: each point is judged alone against the estimated terrain (probabilistic height test, no neighbours).
- beta > 0: neighbours vote (the Markov Random Field part). Compare the beta = 0 column with the others to see what the neighbour term itself adds.
- Best without neighbours: 0.954; best with neighbours: 0.954; plain PMF: 0.942.
