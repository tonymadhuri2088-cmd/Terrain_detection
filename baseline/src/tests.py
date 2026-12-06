"""Quick sanity tests: python tests.py"""
import numpy as np
from synth import make_scene, true_terrain
from filters import remove_outliers, pmf, slope_filter, slope_filter_slow, icm_refine
from evaluate import metrics
from dtm import build_dtm

def test_metrics():
    t = np.array([1, 1, 0, 0, 1], bool)
    m = metrics(t.copy(), t)
    assert m["f1"] == 1 and m["total"] == 0 and m["type1"] == 0 and m["type2"] == 0
    m = metrics(~t, t); assert m["recall"] == 0 and m["total"] == 1

def test_dtm_of_flat_plane():
    rng = np.random.default_rng(1); pts = np.c_[rng.uniform(0, 50, (2000, 2)), np.full(2000, 7.5)]
    dtm, _ = build_dtm(pts, 1.0); assert np.allclose(dtm, 7.5)

def test_slope_filter_fast_equals_slow():
    xyz, _ = make_scene(size=60, density=1.0, seed=2)
    for ms in (0.35, 1.0): assert np.array_equal(slope_filter(xyz, max_slope=ms), slope_filter_slow(xyz, max_slope=ms))

def test_pipeline_on_synthetic_scene():
    xyz, truth = make_scene(size=120, density=2.0, seed=4); keep = remove_outliers(xyz); xc, tc = xyz[keep], truth[keep]
    g, terr = pmf(xc, cell=1.0, max_window=33.0, slope=0.15)
    f_pmf = metrics(g, tc)["f1"]; f_mrf = metrics(icm_refine(xc, g, terr, sigma=0.2, beta=0.1, rounds=5), tc)["f1"]
    assert f_pmf > 0.95 and f_mrf > 0.97, (f_pmf, f_mrf)
    dtm, (x0, y0, c) = build_dtm(xc[icm_refine(xc, g, terr, sigma=0.2, beta=0.1, rounds=5)], 1.0)
    gx, gy = np.meshgrid(x0 + c / 2 + np.arange(dtm.shape[1]) * c, y0 + c / 2 + np.arange(dtm.shape[0]) * c)
    assert np.sqrt(np.mean((dtm - true_terrain(gx, gy))[5:-5, 5:-5] ** 2)) < 0.15

if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"): fn(); print("ok  ", name)
    print("all tests passed")
