"""Segment-level check on the ground labels: remove whole 'ground' patches (e.g. big flat roofs) that stand
clearly above the ground around them.
Idea: after the point-wise filters, a big roof can still look like ground because every point is flat and has flat
neighbours. But as a WHOLE patch it sits on a plateau: its edge is a cliff, and the ground ring around it is lower.
1. Rasterise the ground points (lowest z per cell).  2. Join neighbouring cells whose heights differ by <= link
(a gentle slope stays one patch, a wall cuts it).  3. For each small patch look at its edge: every edge cell is compared with the nearest ground cell outside the patch.
A building is a cliff on (almost) all sides; a hillside patch is not. If at least `frac` of the edge is higher than the
outside by more than `step`, the patch is an object."""
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def remove_plateaus(xyz, ground, cell=1.0, link=0.6, step=1.5, max_area=4000.0, min_cells=6, ring=4, frac=0.8, min_edge=8, frac_cover=0.6):
    g = np.where(ground)[0]
    if len(g) < 50:
        return ground.copy()
    x0, y0 = xyz[:, 0].min(), xyz[:, 1].min()
    ix = ((xyz[g, 0] - x0) / cell).astype(int); iy = ((xyz[g, 1] - y0) / cell).astype(int)
    H, W = iy.max() + 1, ix.max() + 1
    Z = np.full((H, W), np.inf)
    np.minimum.at(Z, (iy, ix), xyz[g, 2])
    valid = np.isfinite(Z)
    idx = -np.ones((H, W), int); idx[valid] = np.arange(valid.sum())
    rows, cols = [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):                      # 4 of the 8 neighbour directions
        ys = slice(0, H - dy); yd = slice(dy, H)
        if dx >= 0: xs = slice(0, W - dx); xd = slice(dx, W)
        else: xs = slice(-dx, W); xd = slice(0, W + dx)
        a, b = Z[ys, xs], Z[yd, xd]
        ok = valid[ys, xs] & valid[yd, xd]
        ok &= np.abs(np.where(ok, np.nan_to_num(a - b, nan=0.0, posinf=0.0, neginf=0.0), 0)) <= link * (1.414 if dx and dy else 1.0) * cell
        rows.append(idx[ys, xs][ok]); cols.append(idx[yd, xd][ok])
    r = np.concatenate(rows); c = np.concatenate(cols); n = int(valid.sum())
    _, comp = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    L = -np.ones((H, W), int); L[valid] = comp
    kill = np.zeros(comp.max() + 1, bool)
    max_cells = max_area / cell ** 2
    objs = ndimage.find_objects(np.where(valid, L + 1, 0))
    for lab, sl in enumerate(objs):
        if sl is None:
            continue
        ys = slice(max(sl[0].start - ring, 0), min(sl[0].stop + ring, H)); xs = slice(max(sl[1].start - ring, 0), min(sl[1].stop + ring, W))
        sub = L[ys, xs]; me = sub == lab
        ncell = int(me.sum())
        if ncell < min_cells or ncell > max_cells:
            continue
        others = valid[ys, xs] & ~me
        edge = me & ~ndimage.binary_erosion(me)
        d, (iy2, ix2) = ndimage.distance_transform_edt(~others, return_indices=True)
        ez = Z[ys, xs]
        e = edge & (d <= ring)
        if e.sum() < min_edge or e.sum() < frac_cover * edge.sum():           # ground must be present around most of the edge
            continue
        diff = ez[e] - ez[iy2[e], ix2[e]]
        cliff = diff > step + 0.3 * d[e] * cell                                # allow for terrain rising with distance
        if cliff.mean() >= frac:
            kill[lab] = True
    out = ground.copy()
    pt_label = L[iy, ix]
    out[g[kill[pt_label]]] = False
    return out
