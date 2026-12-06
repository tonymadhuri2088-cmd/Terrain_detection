# Results on all 15 ISPRS reference samples (F1; every labelled point scored)

## Default settings (cell 1.5 m, window 33.0 m, slope 0.2, slope-filter max_slope 0.35)
| Sample | Points | PMF F1 | Slope F1 | PMF+MRF F1 |
|---|---|---|---|---|
| samp11 | 38,010 | 0.820 | 0.588 | 0.889 |
| samp12 | 52,119 | 0.953 | 0.918 | 0.956 |
| samp21 | 12,960 | 0.963 | 0.987 | 0.981 |
| samp22 | 32,706 | 0.928 | 0.889 | 0.952 |
| samp23 | 25,095 | 0.875 | 0.816 | 0.898 |
| samp24 | 7,492 | 0.931 | 0.909 | 0.949 |
| samp31 | 28,862 | 0.983 | 0.947 | 0.962 |
| samp41 | 11,231 | 0.846 | 0.771 | 0.890 |
| samp42 | 42,470 | 0.944 | 0.934 | 0.947 |
| samp51 | 17,845 | 0.972 | 0.916 | 0.981 |
| samp52 | 22,474 | 0.918 | 0.703 | 0.951 |
| samp53 | 34,378 | 0.899 | 0.832 | 0.934 |
| samp54 | 8,608 | 0.957 | 0.955 | 0.953 |
| samp61 | 35,060 | 0.964 | 0.937 | 0.976 |
| samp71 | 15,645 | 0.934 | 0.935 | 0.958 |
| **mean** | | **0.926** | **0.869** | **0.945** |

## Tuned settings (one global setting per method, chosen by mean F1 on these same samples)
- PMF: cell/window/slope = (1.0, 20.0, 0.3)
- PMF+MRF: cell/window/slope = (1.0, 33.0, 0.15)
- Slope filter: max_slope = 1.0
| Sample | Points | PMF F1 | Slope F1 | PMF+MRF F1 |
|---|---|---|---|---|
| samp11 | 38,010 | 0.882 | 0.815 | 0.899 |
| samp12 | 52,119 | 0.964 | 0.921 | 0.956 |
| samp21 | 12,960 | 0.977 | 0.973 | 0.981 |
| samp22 | 32,706 | 0.908 | 0.904 | 0.963 |
| samp23 | 25,095 | 0.926 | 0.849 | 0.909 |
| samp24 | 7,492 | 0.962 | 0.925 | 0.946 |
| samp31 | 28,862 | 0.972 | 0.909 | 0.962 |
| samp41 | 11,231 | 0.879 | 0.768 | 0.899 |
| samp42 | 42,470 | 0.930 | 0.907 | 0.946 |
| samp51 | 17,845 | 0.974 | 0.966 | 0.981 |
| samp52 | 22,474 | 0.962 | 0.948 | 0.957 |
| samp53 | 34,378 | 0.953 | 0.951 | 0.944 |
| samp54 | 8,608 | 0.944 | 0.886 | 0.954 |
| samp61 | 35,060 | 0.982 | 0.989 | 0.978 |
| samp71 | 15,645 | 0.984 | 0.971 | 0.968 |
| **mean** | | **0.947** | **0.912** | **0.950** |

Note: tuning and scoring use the same samples, so tuned scores are optimistic; the default table is the unbiased comparison.
