# Pre-registration: E6 conservative adaptive iteration (committed BEFORE any judging run)
Production code untouched. E6 is an experimental stopping rule; it never reads ground-truth labels, only labels, heights and the neighbour graph at prediction time.

## What the development investigation (seeds 300-309, synthetic only; no ISPRS, no judging seeds) showed
* Extra rounds help steep slopes at ~1 Type-I point per round and never hurt Type II there (rounds 6-25 at slope 0.6: Type I 15 -> 0).
* Extra rounds hurt low roofs on slopes: Type II 86.8% (round 5) -> 91.3% (round 10).
* Terrain-estimate stability (mean |terrain shift| per round) and label-change fraction do NOT separate the cases: both shrink similarly (convergence != correctness; the low roof "converges" to a wrong labelling).
* What does separate them: the points added in a round. On slopes they continue the surface with ground neighbours (no height step). On the roof they are the leak front touching a physical step (round 6: 2.7% of added points touch a step; slope scenes: 0.0%).
* A first version of the monitor used a fixed 0.8 m jump and fired spuriously on slope 0.6 (step contact 1.4-2.3% per round). It was changed ONCE to a slope-normalised jump (below). No further changes were made; this is the only tuning and it used development seeds only.

## E6 specification (fixed)
1. Rounds 1..R_base are exactly the baseline (R_base = the configuration's `rounds`, 5 for the shipped default).
2. After that, one more baseline round at a time (max 60 rounds in total). For the candidate labels L_r let A_r = labels newly accepted as ground in that round.
3. Step-contact fraction f_r = fraction of points in A_r that have a ground-labelled neighbour (8-NN) with |dz| > 0.5 m + 1.0 * (horizontal distance).
4. SAFETY STOP: if |A_r| >= 20 and f_r > 0.02, reject round r (keep L_{r-1}) and stop.
5. CONVERGENCE STOP: if fewer than 1e-4 of the labels changed in round r, accept L_r and stop.
6. Otherwise accept L_r and continue.
Constants: theta = 0.5 m, max_grad = 1.0, f_max = 0.02, min_added = 20, tol = 1e-4, max rounds = 60.

## Evaluation
* Judging seeds: FRESH 200-209 (100-109 were used for E1-E5, 300-309 for development, 0-9 for diagnosis).
* Steep: slopes 0.3/0.45/0.6 x 60 m/200 m. Guards: flat, slope 0.3, 8 m building on flat, sparse, dense, synth city, diagonal tilt 0.6, sinusoid, 2 m terrace on slope, 1 m terrace on flat, big building tall / low on a slope, 1.2 m low roof on flat terrain.
* Compare B (five rounds), E5 (convergence), E6, on the same scenes. Per-round Type I / II for B/E5/E6 from one traced run per scene.
* ISPRS: evalkit grid (76 configurations) with E6 plugged in (base_rounds = config rounds), protocols.py unchanged; per-sample table. USGS tile default config. Runtime / peak RSS in fresh processes.

## Acceptance (all must hold, else REJECT)
1. Steep recall: mean over (0.45, 0.6) x (60, 200) improves by >= 0.02 on seeds 200-209; no cell worse by > 0.005.
2. Type II: ISPRS LOSO and LOSO-site mean Type II not above baseline by > 0.5 points; in every guard scene mean Type II (roof leakage) not above baseline by > 0.5 points.
3. Hillside: in every guard scene mean Type I not above baseline by > 0.5 points and no hillside/terrace mask recall drop > 0.5 points.
4. ISPRS: LOSO and LOSO-site mean F1 not below baseline by > 0.2 points, paired-bootstrap CI lower bound > -1.0, no sample worse than -2.0 points; per-sample results reported.
5. All 26 existing tests pass (production code unchanged).
6. Runtime/memory reported honestly (no pass/fail, but reported next to E5).
No further variants will be created after E6, whatever the outcome.
