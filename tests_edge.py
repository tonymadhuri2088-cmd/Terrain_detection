"""Edge-case and regression tests (run: python tests_edge.py). Complements tests.py."""
import os, tempfile, subprocess, sys, numpy as np
from pipeline import Config, classify
from lasio import InputError, write_las, read_las_full, validate_las, read_txt
from dtm import build_dtm, save_geotiff, validate_geotiff
from agent import refine
from filters import icm_refine, pmf, remove_outliers
from scipy.spatial import cKDTree

def plane(n=4000, slope=0.0, seed=0, size=60):
    r = np.random.default_rng(seed); x, y = r.uniform(0, size, (2, n)); return np.c_[x, y, slope * x + r.normal(0, 0.03, n)]
def raises(f, exc=InputError):
    try: f()
    except exc: return True
    return False

def test_empty(): assert raises(lambda: classify(np.empty((0, 3))))
def test_too_few_points(): assert raises(lambda: classify(plane(20)))
def test_wrong_shape(): assert raises(lambda: classify(np.zeros((100, 2))))
def test_all_same_xy(): assert raises(lambda: classify(np.c_[np.zeros(100), np.zeros(100), np.arange(100.)]))
def test_nan_points_dropped():
    p = plane(); p[:10, 2] = np.nan; g, info = classify(p); assert not g[:10].any() and info["n_nonfinite"] == 10 and g.sum() > 3000
def test_duplicates_ok():
    p = plane(); p = np.vstack([p, p[:500]]); g, _ = classify(p); assert g.sum() > 3000
    d, _ = build_dtm(np.vstack([p[:100], p[:100]]), 1.0); assert np.isfinite(d).all()
def test_collinear_dtm():
    t = np.linspace(0, 50, 30); d, _, info = build_dtm(np.c_[t, t, t * 0.1], 1.0, return_info=True); assert np.isfinite(d).all() and info["method"] == "nearest"
def test_dtm_empty(): assert raises(lambda: build_dtm(np.empty((0, 3))), ValueError)
def test_flat():
    g, _ = classify(plane(slope=0.0)); assert g.mean() > 0.97
def test_moderate_slope_kept():
    g, _ = classify(plane(8000, slope=0.3)); assert g.mean() > 0.97, g.mean()      # 17 degrees
def test_very_steep_slope_known_limit():
    # KNOWN LIMITATION (see LIMITATIONS in README): a uniform 31-degree slope loses ground recall (measured 0.84; PMF alone 0.51).
    g, _ = classify(plane(8000, slope=0.6)); assert 0.7 < g.mean() < 0.95, g.mean()
def test_sparse():
    g, _ = classify(plane(300, size=200)); assert g.sum() > 0
def test_dense():
    g, _ = classify(plane(60000, size=60)); assert g.mean() > 0.97
def test_building_removed():
    p = plane(8000); inside = (p[:, 0] > 20) & (p[:, 0] < 35) & (p[:, 1] > 20) & (p[:, 1] < 35); p[inside, 2] += 8
    g, _ = classify(p); assert g[inside].mean() < 0.05 and g[~inside].mean() > 0.95
def test_boundary_points_classified():
    p = plane(8000); g, _ = classify(p); edge = (p[:, 0] < 2) | (p[:, 0] > 58); assert g[edge].mean() > 0.9
def test_reproducible_and_thread_independent():
    from synth import make_scene
    np.random.seed(1); xyz, _ = make_scene(); a, _ = classify(xyz, Config(workers=1)); b, _ = classify(xyz, Config(workers=-1)); c, _ = classify(xyz, Config(workers=2))
    assert (a == b).all() and (a == c).all()
def test_agent_identical_to_baseline_icm():
    p = plane(3000); p[:300, 2] += 5; keep = remove_outliers(p); p = p[keep]; g0, terr = pmf(p, cell=1.0, max_window=33.0, slope=0.15)
    _, nb = cKDTree(p[:, :2]).query(p[:, :2], k=9); nb = nb[:, 1:]
    assert (refine(p, g0, nb) == icm_refine(p, g0, terr)).all()
def test_geotiff_roundtrip():
    d = np.random.default_rng(0).random((20, 30)); f = os.path.join(tempfile.mkdtemp(), "t.tif"); save_geotiff(f, d, (100.0, 200.0, 1.0), crs="EPSG:32633")
    facts = validate_geotiff(f, expected_shape=d.shape, expected_cell=1.0, expect_crs=True); assert facts["nodata"] == -9999.0 and facts["bounds"][0] == 100.0
def test_las_roundtrip_and_noise_drop():
    xyz = plane(500); g = xyz[:, 2] < 0.02; f = os.path.join(tempfile.mkdtemp(), "t.las"); sc = write_las(f, xyz, g); validate_las(f, xyz, g, sc)
    d = read_las_full(f); assert len(d["xyz"]) == 500 and d["ref"] is not None
def test_las_without_ground_gives_no_reference():
    xyz = plane(200); f = os.path.join(tempfile.mkdtemp(), "t.las"); write_las(f, xyz, np.zeros(200, bool)); assert read_las_full(f)["ref"] is None
def test_bad_files():
    d = tempfile.mkdtemp(); f = os.path.join(d, "x.las"); open(f, "w").write("not a las"); 
    from lasio import read_las_full as r; assert raises(lambda: r(f)); e = os.path.join(d, "e.txt"); open(e, "w").write(""); assert raises(lambda: read_txt(e))
def test_cli_exit_codes_and_outputs():
    d = tempfile.mkdtemp(); r = subprocess.run([sys.executable, "main.py", "--out", d], capture_output=True, text=True); assert r.returncode == 0, r.stderr
    assert all(os.path.exists(os.path.join(d, f)) for f in ("dtm.tif", "classified.las", "report.json", "run.log", "result.png"))
    r = subprocess.run([sys.executable, "main.py", "nope.las", "--out", d], capture_output=True, text=True); assert r.returncode == 2 and "not found" in r.stderr
    r = subprocess.run([sys.executable, "main.py", "--sigma", "-1", "--out", d], capture_output=True, text=True); assert r.returncode == 2
def test_config_validation():
    assert raises(lambda: Config(sigma=0).validate()) and raises(lambda: Config(rounds=-1).validate())

if __name__ == "__main__":
    fails = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except Exception as e: fails += 1; print("FAIL", n, type(e).__name__, e)
    print("all edge tests passed" if not fails else f"{fails} FAILED"); sys.exit(1 if fails else 0)
