# Demo video: shot list and script (about 4 minutes)

Before recording: double-click `run_demo.bat` (it runs `preflight.py`, then opens the app at http://localhost:8501). Browser zoom 110 to 125 %, notifications off, webcam on, record with OBS or the Windows Game Bar (Win+Alt+R). Do one dry run.

| time | on screen | say |
|---|---|---|
| 0:00-0:20 | Page header with the four names | "Hello, I am Tony Madhuri, with Aravind Reddy, Krrish Shandilya and Vineet Sinha. Our project is Terrain DTM extraction from LiDAR." |
| 0:20-0:50 | Same page | Problem: LiDAR points hit buildings and trees as well as ground; we need the bare-earth surface (DTM) for flood models and planning, so every point must be ground or non-ground. |
| 0:50-1:20 | Press **Run** (samp11 selected) | Our method: a morphological filter gives a first guess, then a probabilistic agent estimates the terrain, scores each point against a ground model and relabels, and repeats five times. |
| 1:20-1:50 | F1 cards and comparison table | "On this hard sample the agent scores 91.5 F1 against 85.1 for the standard PMF filter and 58.8 for the slope filter. This is one sample; the held-out result over 15 samples is 96.1 against 94.7." |
| 1:50-2:20 | **Classification** tab, then **Error map** | Reference vs methods; red = ground the method missed, blue = objects kept as ground. The agent has fewer red points. |
| 2:20-3:00 | **Why 5 rounds?** tab | "Round 1 is a single pass. Each extra round re-estimates the terrain from the new labels, and F1 rises from 89.8 to 91.5 and flattens at five. That is our novelty." |
| 3:00-3:25 | **DTM** tab, then **Downloads** | The extracted 1 m bare-earth model; we export a classified LAS and a GeoTIFF. |
| 3:25-3:50 | Slide or README with the table | Honest limits: 15 samples, settings chosen after seeing them, DTM error is agreement with labelled ground, large buildings and steep embankments are the weak spots. |
| 3:50-4:05 | Header again | "Code, report and a live demo are on GitHub. Thank you." |

Tips: keep sample = samp11 (the curve rises there; on samp12 it is flat, which is true but a weaker story). Do not drag sliders while scrolling. If the app errors, run `python preflight.py` and read the FAIL line. Backup demo: `python main.py data/reference/samp11.txt --out demo_out/samp11 --compare`.
