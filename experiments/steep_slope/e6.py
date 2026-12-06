"""E6 (conservative adaptive iteration) and the per-round tracer used to investigate it. Experimental only.
Prediction-time information only: labels, heights, neighbour graph. Truth labels are never read here."""
import numpy as np
from scipy.spatial import cKDTree
from agent import _ground_terrain

def _round(xyz, labels, nb, sigma=0.2, beta=0.1, iters=6, below_pen=6.0):
    """One baseline round (identical maths to agent.refine). Returns new labels and the terrain used."""
    k = nb.shape[1]; terr, _, _ = _ground_terrain(xyz, labels); resid = xyz[:, 2] - terr
    e_g = 0.5 * (resid / sigma) ** 2 + np.log(sigma); e_n = -np.log(0.5 / 15.0) * np.ones_like(resid); e_n = np.where(resid > 0, e_n, e_n + below_pen)
    for _ in range(iters):
        fg = labels[nb].mean(1); new = (e_g + beta * k * (1 - fg)) <= (e_n + beta * k * fg)
        if (new == labels).all(): break
        labels = new
    return labels, terr

def step_contact_fraction(xyz, nb, new_labels, added, theta=0.5, max_grad=1.0):
    """Fraction of newly-added points that touch a ground-labelled neighbour whose height differs by more than a SLOPE-NORMALISED
    allowance: |dz| > theta + max_grad * horizontal_distance (a physical step, not a hillside up to 45 degrees)."""
    idx = np.where(added)[0]
    if len(idx) == 0: return 0.0, 0
    n = nb[idx]; dxy = np.hypot(*(xyz[n, :2] - xyz[idx, None, :2]).transpose(2, 0, 1)); jump = np.abs(xyz[idx, 2][:, None] - xyz[n, 2]) > theta + max_grad * dxy
    return float((jump & new_labels[n]).any(1).mean()), len(idx)

def refine_e6(xyz, init, nb, base_rounds=5, max_rounds=60, tol=1e-4, theta=0.5, fmax=0.02, min_added=20, info=None, **kw):
    """Rounds 1..base_rounds are exactly the baseline. After that, one extra round at a time; the round is REJECTED (and iteration stops)
    if >= min_added points were added and more than fmax of them touch a >theta step; iteration also stops when < tol of labels change."""
    labels = init.copy(); n_rounds = 0; stop = "max"
    for r in range(1, max_rounds + 1):
        if labels.sum() < 8: stop = "tiny"; break
        new, _ = _round(xyz, labels, nb, **kw)
        if r > base_rounds:
            added = new & ~labels; f, na = step_contact_fraction(xyz, nb, new, added, theta)
            if na >= min_added and f > fmax: stop = "step_contact"; break
            ch = float((new != labels).mean()); labels = new; n_rounds = r
            if ch < tol: stop = "converged"; break
        else:
            labels = new; n_rounds = r
    if info is not None: info.update(rounds_used=n_rounds, stop=stop)
    return labels

def trace(xyz, init, nb, max_rounds=40, theta=0.5, tol=1e-4, **kw):
    """Run baseline rounds to convergence (or max_rounds) and record, for each round r: labels, fraction changed, terrain stability, step-contact fraction of added points."""
    labels = init.copy(); out = []; prev_terr = None
    for r in range(1, max_rounds + 1):
        if labels.sum() < 8: break
        new, terr = _round(xyz, labels, nb, **kw); added = new & ~labels; removed = ~new & labels
        f, na = step_contact_fraction(xyz, nb, new, added, theta)
        both = new & labels
        stab = float(np.abs(terr[both] - prev_terr[both]).mean()) if prev_terr is not None and both.any() else np.nan
        out.append(dict(r=r, labels=new.copy(), frac_changed=float((new != labels).mean()), n_added=int(added.sum()), n_removed=int(removed.sum()), step_contact_f=f, terrain_shift_mean=stab))
        prev_terr = terr; ch = out[-1]["frac_changed"]; labels = new
        if ch < tol and r > 5: break
    return out
