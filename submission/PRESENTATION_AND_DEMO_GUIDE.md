# Showcase submission guide (deadline 8 Dec 2026, 11:59 PM)

Files to submit (names from the form):
- `AD24B1012_Terrain_DTM_Extraction_from_LiDAR.mp4` (your recording: 720p, at most 7 min, at most 50 MB, face visible all the time)
- `AD24B1012_Terrain_DTM_Extraction_from_LiDAR_Info.pdf` (already made, exactly 1 page, 10 pt; in `submission/`)

Check the roll number format on the form (AD24B1012) before you rename.

## Recording plan (7 min)
| time | part | slide / action |
|---|---|---|
| 0:00-0:15 | Say your name, roll number, title | slide 1 |
| 0:15-1:05 | Introduction | slide 2 |
| 1:05-1:50 | Motivation | slide 3 |
| 1:50-2:20 | Objectives | slide 4 |
| 2:20-3:15 | Novelty and validation | slide 5 |
| 3:15-4:00 | Proposed method | slide 6 |
| 4:00-4:40 | Results and comparison | slides 7, 8 |
| 4:40-5:00 | Conclusion | slide 9 |
| 5:00-7:00 | Live demo (below) | terminal, webcam on |

The full words to say are in the speaker notes of each slide (about 600 words for 5 minutes: read them naturally, do not recite).

## Live demo (2 minutes), in PowerShell or a terminal
Open the project folder first and activate your environment. Use `python` on Windows (`python3` is not installed there). Pre-type nothing as a screenshot; run each command on camera.

1. (0:00-0:35) **Run the pipeline** on a real labelled sample, with the comparison:
   `python main.py data/reference/samp11.txt --out demo_out/samp11 --compare`
   About 6 s on my VM. It prints the number of points, outliers removed, PMF-alone vs agent ground count and the agent F1. Say: "this is the 5-round agent on ISPRS sample 11."
2. (0:35-1:05) **Show the metrics proof**: `type demo_out\samp11\report.json` (Linux: `cat`). Point at `metrics` and `comparison`. Values on my VM for this one hard sample at default settings (not held-out): agent F1 0.915, PMF 0.851, slope filter 0.587. Say clearly these are one sample; the held-out table is on the slide.
3. (1:05-1:30) **Show outputs**: open `demo_out\samp11\result.png`, and show `classified.las` and `dtm.tif` exist (`dir demo_out\samp11`). Say: GeoTIFF, NoData -9999.
4. (1:30-1:50) **Show the held-out table**: `type docs\tables\baseline_vs_pmf.md` -> LOSO rows: PMF 94.66, agent 96.12. This backs the slide's +1.46 claim.
5. (1:50-2:00) **Show tests**: `python tests.py` -> "all tests passed" (4 tests, 2 s). Mention 27 tests in total.

Do a dry run first and time it; if it is over 2 minutes, drop step 3 or 5.

## Claim -> proof
| claim in the presentation | proof in the demo |
|---|---|
| pipeline produces classified LAS, GeoTIFF DTM, visual | step 3 |
| agent beats PMF and slope filter | step 2 (one sample), step 4 (held-out) |
| precision, recall, F1, Type I/II | step 2 (`report.json`) |
| tested, reproducible | step 5 and `docs/VERIFICATION_REPORT.md` |

## Recording and size
- Show the deck from the Slides artifact (Present mode) or download it as PowerPoint, then record with OBS: Display Capture plus Video Capture Device (webcam, small, in a corner), 1280x720, 30 fps.
- Check the file size. If over 50 MB, compress in HandBrake: preset Fast 720p30, RF 28 (30 if still too big), audio AAC 64 kbps. Then watch the compressed video once to check that your face, slides and terminal text are readable (increase the terminal font size before recording).
- Honest wording to keep: DTM error is agreement with labelled ground, not absolute accuracy; the held-out F1 is optimistic because the configuration grid was designed after seeing the samples.

## Optional: visual demo UI (instead of the terminal steps)
Install once: `pip install streamlit` (in the project folder, same environment). Start: `streamlit run demo_app.py` (opens http://localhost:8501).
Suggested 2 minutes: (1) samp11 is preselected, press **Run**: show the F1 cards and the comparison table (agent 91.5, PMF 85.1, slope 58.8; one sample, not held-out). (2) **Classification** tab: reference vs agent vs PMF vs slope. (3) **Error map** tab: red = missed ground, blue = objects kept as ground. (4) Move **Rounds** to 1, Run, then back to 5: F1 rises, which is the novelty (re-estimating the terrain). (5) **DTM** tab and **Downloads** (classified.las, dtm.tif). Keep `python tests.py` as the last 10 seconds. Do a dry run first: if the UI fails on the day, use the terminal steps above.
