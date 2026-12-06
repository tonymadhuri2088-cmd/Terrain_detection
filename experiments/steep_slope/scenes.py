"""Synthetic scenes with exact truth. scene(name, seed) -> dict(xyz, truth(bool ground), tfun(X,Y)->true terrain or None, masks{name: bool})."""
import os
import numpy as np
from synth import make_scene, true_terrain
SEED0 = int(os.environ.get('SEED0', 100)); SEEDS = list(range(SEED0, SEED0 + 10)); DENS = 2.2222

def _pts(n, size, rng): return rng.uniform(0, size, (2, n))

def steep(slope, size, seed, direction="x"):
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng)
    f = (lambda X, Y: slope * X) if direction == "x" else (lambda X, Y: slope * (X + Y) / np.sqrt(2))
    z = f(x, y) + rng.normal(0, .03, n); up = (size - x) < 16
    return dict(xyz=np.c_[x, y, z], truth=np.ones(n, bool), tfun=f, masks={"uphill_edge": up, "interior": ~up})

def sine(seed, size=60, lam=40.0, ms=0.6):
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng); A = ms * lam / (2 * np.pi)
    f = lambda X, Y: A * np.sin(2 * np.pi * X / lam)
    return dict(xyz=np.c_[x, y, f(x, y) + rng.normal(0, .03, n)], truth=np.ones(n, bool), tfun=f, masks={})

def step(seed, size=60, slope=0.3, h=2.0):
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng); f = lambda X, Y: slope * X + h * (X > size / 2)
    return dict(xyz=np.c_[x, y, f(x, y) + rng.normal(0, .03, n)], truth=np.ones(n, bool), tfun=f, masks={"near_step": np.abs(x - size / 2) < 5})

def building_flat(seed, size=60, h=8.0):
    rng = np.random.default_rng(seed); n = 8000; x, y = _pts(n, size, rng); z = rng.normal(0, .03, n); inside = (x > 20) & (x < 35) & (y > 20) & (y < 35)
    z = z + h * inside; return dict(xyz=np.c_[x, y, z], truth=~inside, tfun=lambda X, Y: 0 * X, masks={"roof": inside, "near_roof_ground": (~inside) & (x > 14) & (x < 41) & (y > 14) & (y < 41)})

def big_building(seed, h_up, size=120, slope=0.3, fp=(46, 74)):
    """28 x 28 m flat roof (inside the 33 m PMF window) on a slope-0.3 hillside. Roof is h_up above the ground at its UPHILL edge
    (so it stands (h_up + 0.3*28) above the ground at its downhill edge). No ground returns under the roof."""
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng); a, b = fp
    inside = (x > a) & (x < b) & (y > a) & (y < b); roof_z = slope * b + h_up
    z = np.where(inside, roof_z, slope * x) + rng.normal(0, .03, n)
    d_out = np.maximum.reduce([a - x, x - b, a - y, y - b])               # >0 outside footprint (Chebyshev-like distance)
    return dict(xyz=np.c_[x, y, z], truth=~inside, tfun=lambda X, Y: slope * X,
        masks={"roof": inside, "roof_uphill_3m": inside & (x > b - 3), "roof_downhill_3m": inside & (x < a + 3), "hill_adjacent_6m": (~inside) & (d_out < 6),
               "hill_uphill_side": (~inside) & (x > b) & (x < b + 10) & (y > a) & (y < b), "hill_other": (~inside) & (d_out >= 6)})

def low_roof_flat(seed, size=60, h=1.2):
    """20 x 20 m flat roof only 1.2 m above FLAT terrain."""
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng); inside = (x > 20) & (x < 40) & (y > 20) & (y < 40)
    return dict(xyz=np.c_[x, y, rng.normal(0, .03, n) + h * inside], truth=~inside, tfun=lambda X, Y: 0 * X, masks={"roof": inside, "ground_near_roof": (~inside) & (x > 14) & (x < 46) & (y > 14) & (y < 46)})

def step_flat(seed, size=60, h=1.0):
    """1 m terrace step on flat ground (legitimate terrain discontinuity)."""
    rng = np.random.default_rng(seed); n = int(DENS * size ** 2); x, y = _pts(n, size, rng); f = lambda X, Y: h * (X > size / 2)
    return dict(xyz=np.c_[x, y, f(x, y) + rng.normal(0, .03, n)], truth=np.ones(n, bool), tfun=f, masks={"near_step": np.abs(x - size / 2) < 5})

def city(seed): xyz, g = make_scene(size=200, density=2.0, seed=seed); return dict(xyz=xyz, truth=g, tfun=lambda X, Y: true_terrain(X, Y), masks={})

def get(name, seed):
    if name.startswith("steep_"): _, s, t = name.split("_"); return steep(float(s[1:]), int(t[1:]), seed)
    return {"G_flat": lambda s: steep(0.0, 60, s), "G_slope0.3": lambda s: steep(0.3, 60, s), "G_bld8_flat": building_flat,
            "G_sparse": lambda s: _sparse(s), "G_dense": lambda s: _dense(s), "G_city": city, "G_diag0.6": lambda s: steep(0.6, 60, s, "diag"),
            "G_sine": sine, "G_step": step, "G_bigbld_tall": lambda s: big_building(s, 3.0), "G_bigbld_low": lambda s: big_building(s, 1.5), "G_lowroof_flat": low_roof_flat, "G_step1_flat": step_flat}[name](seed)
def _sparse(seed):
    rng = np.random.default_rng(seed); n = 300; x, y = _pts(n, 200, rng); return dict(xyz=np.c_[x, y, rng.normal(0, .03, n)], truth=np.ones(n, bool), tfun=lambda X, Y: 0 * X, masks={})
def _dense(seed):
    rng = np.random.default_rng(seed); n = 60000; x, y = _pts(n, 60, rng); return dict(xyz=np.c_[x, y, rng.normal(0, .03, n)], truth=np.ones(n, bool), tfun=lambda X, Y: 0 * X, masks={})
STEEP = [f"steep_s{s}_t{t}" for s in (0.3, 0.45, 0.6) for t in (60, 200)]
GUARDS = ["G_flat", "G_slope0.3", "G_bld8_flat", "G_sparse", "G_dense", "G_city", "G_diag0.6", "G_sine", "G_step", "G_bigbld_tall", "G_bigbld_low", "G_lowroof_flat", "G_step1_flat"]
