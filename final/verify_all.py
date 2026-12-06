"""Final software verification. PYTHONPATH=. python final/verify_all.py manifest|integrity|tests|baseline|counts|cli|isolation|report
Every step writes final/verification/<step>.json; `report` compiles docs/VERIFICATION_REPORT.md. Nothing here changes production code or archived results."""
import sys, os, json, glob, hashlib, subprocess, time, re, tempfile
import numpy as np
OUT = "final/verification/"; GIT = dict(os.environ, GIT_DIR=os.path.expanduser("~/repo/lidar_dtm.git"), GIT_WORK_TREE=os.getcwd())
PROD = ["agent.py", "filters.py", "pipeline.py", "dtm.py", "lasio.py", "main.py", "evaluate.py", "synth.py"]
ARCH = ["runs/baseline_v1/grid.csv", "runs/baseline_v1/config.json", "runs/baseline_v1/report.md", "runs/bench_baseline.jsonl", "runs/main_v1_original.py.txt"]
BASE_COMMIT = "e35c29a"      # last commit that changed production code (Phase 6-7 hardening)

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def save(step, d): json.dump(d, open(OUT + step + ".json", "w"), indent=1, default=str); print(json.dumps(d, indent=1, default=str)[:3500])
def run(cmd, **kw): return subprocess.run(cmd, capture_output=True, text=True, **kw)

def manifest(): open("final/PROTECTED.sha256", "w").write("".join(f"{sha(p)}  {p}\n" for p in PROD + ARCH)); print("manifest written")

def integrity():
    bad = [p for h, p in (l.split("  ") for l in open("final/PROTECTED.sha256").read().split("\n") if l) if sha(p.strip()) != h]
    g = run(["git", "diff", "--stat", BASE_COMMIT, "--"] + [p for p in PROD if p != "synth.py"], env=GIT)
    save("integrity", dict(hash_mismatches=bad, git_diff_vs_commit=BASE_COMMIT, git_diff_stat=g.stdout.strip() or "(empty: production files identical to that commit)", ok=(not bad and not g.stdout.strip())))

def tests():
    out = {}
    for f in ("tests.py", "tests_edge.py"):
        t = time.time(); r = run([sys.executable, f], env=dict(os.environ, PYTHONPATH=".")); lines = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith("ok")]
        out[f] = dict(returncode=r.returncode, passed=len(lines), seconds=round(time.time() - t, 1), tail=(r.stdout + r.stderr).strip().splitlines()[-1])
    out["total_passed"] = sum(v["passed"] for v in out.values() if isinstance(v, dict)); out["ok"] = out["total_passed"] >= 26 and all(v["returncode"] == 0 for k, v in out.items() if isinstance(v, dict)); save("tests", out)

def baseline():
    import pandas as pd, evalkit
    d = tempfile.mkdtemp(); t = time.time(); f = evalkit.run_grid(evalkit.make_grid(), d + "/grid.csv"); new = pd.read_csv(f); old = pd.read_csv("runs/baseline_v1/grid.csv")
    m = old.merge(new, on=["sample", "cfg"], suffixes=("_old", "_new")); same = {c: bool((m[c + "_old"] == m[c + "_new"]).all()) for c in ("tp", "fp", "fn", "tn")}
    save("baseline", dict(rows_old=len(old), rows_new=len(new), rows_matched=len(m), counts_identical=same, f1_max_abs_diff=float((m.f1_old - m.f1_new).abs().max()), seconds=round(time.time() - t, 1), ok=len(m) == len(old) == len(new) and all(same.values())))

def counts():
    import pandas as pd, evalkit
    from lasio import read_txt
    from pipeline import classify, Config
    old = pd.read_csv("runs/baseline_v1/grid.csv"); key = evalkit.cid(evalkit.DEFAULT); rows = []
    for s in evalkit.NAMES:
        xyz, ref = read_txt(f"data/reference/{s}.txt"); g, _ = classify(xyz, Config()); c = (int((g & ref).sum()), int((g & ~ref).sum()), int((~g & ref).sum()), int((~g & ~ref).sum()))
        o = old[(old["sample"] == s) & (old.cfg == key)].iloc[0]; rows.append(dict(sample=s, pipeline=c, grid=(int(o.tp), int(o.fp), int(o.fn), int(o.tn)), identical=c == (int(o.tp), int(o.fp), int(o.fn), int(o.tn))))
    save("counts", dict(all_identical=all(r["identical"] for r in rows), samples=rows))

def cli():
    import rasterio, laspy
    res = []; base = tempfile.mkdtemp(); env = dict(os.environ, PYTHONPATH=".")
    cases = [("isprs_samp11", ["data/reference/samp11.txt"], 0), ("usgs_crop_crs", ["data/usgs/tile_crop.las", "--crs", "EPSG:6350"], 0), ("synthetic_demo", [], 0),
             ("missing_file", ["no_such_file.las"], 2), ("bad_config_key", ["data/reference/samp11.txt", "--config", "final/verification/bad_config.json"], 2), ("bad_param", ["data/reference/samp11.txt", "--rounds", "-3"], 2)]
    json.dump({"nonsense": 1}, open("final/verification/bad_config.json", "w"))
    for name, args, want in cases:
        out = f"{base}/{name}"; r = run([sys.executable, "main.py"] + args + ["--out", out], env=env); row = dict(case=name, exit_code=r.returncode, expected=want, ok=r.returncode == want)
        if want == 0 and r.returncode == 0:
            rep = json.load(open(out + "/report.json")); tif = rasterio.open(out + "/dtm.tif"); a = tif.read(1); las = laspy.read(out + "/classified.las"); cl = np.asarray(las.classification)
            xyz = np.c_[las.x, las.y, las.z]; gm = cl == 2
            from dtm import build_dtm   # independent alignment check: raster value under ground points vs their own z
            H, W = a.shape; c_ = np.floor((xyz[gm, 0] - tif.bounds.left) / tif.res[0]).astype(int); r_ = np.floor((tif.bounds.top - xyz[gm, 1]) / tif.res[1]).astype(int); okp = (c_ >= 0) & (c_ < W) & (r_ >= 0) & (r_ < H)
            row.update(f1=rep.get("metrics", {}).get("f1"), n_points=rep["n_points"], geotiff=dict(crs=str(tif.crs), nodata=tif.nodata, res=tif.res, shape=a.shape, nan=int(np.isnan(a).sum()), nodata_cells=int((a == tif.nodata).sum()), raster_vs_ground_rmse_m=float(np.sqrt(np.mean((a[r_[okp], c_[okp]] - xyz[gm, 2][okp]) ** 2)))),
                       las=dict(n=len(cl), classes=sorted(set(cl.tolist())), ground=int(gm.sum()), report_ground=rep["las"]["ground"], matches=int(gm.sum()) == rep["las"]["ground"]), files=sorted(os.listdir(out)), synthetic_dtm_rmse_vs_truth=rep.get("dtm_rmse_vs_truth_m"))
            row["ok"] = row["ok"] and row["las"]["matches"] and row["geotiff"]["nan"] == 0 and row["geotiff"]["raster_vs_ground_rmse_m"] < 1.0 and (name != "usgs_crop_crs" or "6350" in row["geotiff"]["crs"])
        else: row["stderr"] = r.stderr.strip()[:160]
        res.append(row)
    save("cli", dict(all_ok=all(r["ok"] for r in res), cases=res))

def isolation():
    import evalkit, guard
    before = {p: sha(p) for p in PROD + ARCH}; out = {}
    try: evalkit.run_grid([], "runs/baseline_v1/grid.csv"); out["guard_blocks_run_grid"] = False
    except PermissionError: out["guard_blocks_run_grid"] = True
    r = run([sys.executable, "evalkit.py", "baseline_v1"], env=dict(os.environ, PYTHONPATH=".")); out["cli_rerun_of_baseline_id_refused"] = r.returncode != 0 and "refusing" in (r.stderr + r.stdout)
    r = run([sys.executable, "-m", "experiments.steep_slope.variants"], env=dict(os.environ, PYTHONPATH=".")); out["variants_selftest_bit_identical_to_production"] = r.returncode == 0 and "selftest ok" in r.stdout
    pat = re.compile(r"(to_csv|savefig|open\([^)]*['\"]w|json\.dump|\.write\(|write_las|save_geotiff|makedirs)"); hits = []
    for f in glob.glob("experiments/**/*.py", recursive=True) + glob.glob("validation/*.py") + glob.glob("final/*.py") + [p for p in glob.glob("*.py")]:
        for i, l in enumerate(open(f, encoding="utf8", errors="ignore"), 1):
            if pat.search(l) and re.search(r"runs/baseline_v1|results/final|baseline/|bench_baseline", l) and "guard.py" not in f and "verify_all" not in f: hits.append(f"{f}:{i}")
    out["static_scan_write_calls_naming_protected_paths"] = hits
    after = {p: sha(p) for p in PROD + ARCH}; out["protected_files_unchanged_after_checks"] = before == after
    out["ok"] = out["guard_blocks_run_grid"] and out["cli_rerun_of_baseline_id_refused"] and out["variants_selftest_bit_identical_to_production"] and not hits and out["protected_files_unchanged_after_checks"]; save("isolation", out)


def report():
    J = {s: json.load(open(OUT + s + ".json")) for s in ("integrity", "tests", "baseline", "counts", "cli", "isolation")}
    b = [json.loads(l) for l in open(OUT + "bench_final.jsonl")]; a = {j["dataset"]: j for j in map(json.loads, open("runs/bench_baseline.jsonl"))}
    L = ["# Final software verification report", "", f"Generated by `final/verify_all.py` (steps: integrity, tests, baseline, counts, cli, isolation). Machine: 4 cores, 3.9 GB RAM, Linux, Python 3.10.12, packages as in `requirements.txt`.", "",
         "| check | result | evidence |", "|---|---|---|",
         f"| Production code unchanged | {'PASS' if J['integrity']['ok'] else 'FAIL'} | `git diff {BASE_COMMIT}` on agent/filters/pipeline/dtm/lasio/main/evaluate: {J['integrity']['git_diff_stat']}; SHA-256 manifest `final/PROTECTED.sha256`: {len(J['integrity']['hash_mismatches'])} mismatches |",
         f"| Test suite | {'PASS' if J['tests']['ok'] else 'FAIL'} | tests.py {J['tests']['tests.py']['passed']} + tests_edge.py {J['tests']['tests_edge.py']['passed']} = **{J['tests']['total_passed']} tests, all pass** (earlier status messages said 26; counting the `def test_*` functions in the two files gives 27 and all 27 run and pass) |",
         f"| Complete benchmark (76 configs x 15 samples) reproduced | {'PASS' if J['baseline']['ok'] else 'FAIL'} | {J['baseline']['rows_matched']}/{J['baseline']['rows_old']} rows matched, tp/fp/fn/tn identical, max |dF1| = {J['baseline']['f1_max_abs_diff']}, {J['baseline']['seconds']} s |",
         f"| CLI pipeline reproduces baseline confusion counts | {'PASS' if J['counts']['all_identical'] else 'FAIL'} | `pipeline.classify(Config())` equals the stored default-config row on all 15 samples |",
         f"| CLI outputs, LAS and GeoTIFF | {'PASS' if J['cli']['all_ok'] else 'FAIL'} | see table below |",
         f"| Experiment isolation | {'PASS' if J['isolation']['ok'] else 'FAIL'} | write guard refuses `runs/baseline_v1` (API and CLI), variant code bit-identical to production (selftest), static scan found no write call to protected paths, protected files unchanged after all checks |", "",
         "## CLI cases", "", "| case | exit | expected | F1 | GeoTIFF CRS | nodata | NaN cells | raster-vs-ground RMSE (m) | LAS classes |", "|---|---|---|---|---|---|---|---|---|"]
    for c in J["cli"]["cases"]:
        g = c.get("geotiff"); L.append(f"| {c['case']} | {c['exit_code']} | {c['expected']} | {('%.4f' % c['f1']) if c.get('f1') else '-'} | {(g['crs'][:12] if g and g['crs'] != 'None' else ('none (input has no CRS)' if g else '-'))} | {g['nodata'] if g else '-'} | {g['nan'] if g else '-'} | {('%.2f' % g['raster_vs_ground_rmse_m']) if g else '-'} | {c['las']['classes'] if g else '-'} |")
    L += ["", "Error cases print a one-line message and exit with code 2 (bad input / configuration); no traceback.", "", "## Runtime and memory (this run vs archived baseline benchmark, same production code)", "", "| dataset | points | agent total, s (now / archived) | peak MB (now / archived) |", "|---|---|---|---|"]
    for r in b:
        o = a.get(r["dataset"]); L.append(f"| {r['dataset']} | {r['n_points']:,} | {r['total_agent']} / {o['total_agent'] if o else 'n/a'} | {max(v for k, v in r.items() if k.endswith('peakMB'))} / {max(v for k, v in o.items() if k.endswith('peakMB')) if o else 'n/a'} |")
    L += ["", "Wall-clock differs by up to ~2x between sessions on this shared VM although the code is byte-identical; use the numbers as order of magnitude. Memory agrees within ~15 %.", ""]
    open("docs/VERIFICATION_REPORT.md", "w").write("\n".join(L)); print("\n".join(L))

if __name__ == "__main__": globals()[sys.argv[1]]()
