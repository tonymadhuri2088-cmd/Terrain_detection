"""Cut a manageable window out of a big USGS 3DEP tile and write it as a small LAS.
 - drops USGS noise classes (7 low, 18 high), keeps class 2 (ground) and class 1 (everything else)
 - picks the 250 m x 250 m window with the most terrain relief, since flat empty windows are not interesting
 - thins to at most 2 points per square metre (keeps runtime reasonable)
Usage: python prepare_usgs.py tile.laz out.las"""
import sys, laspy, numpy as np
from lasio import write_las

src, dst, W = sys.argv[1], sys.argv[2], 250.0
las = laspy.read(src)
cls = np.asarray(las.classification)
m = np.isin(cls, (1, 2))
xyz = np.c_[las.x, las.y, las.z][m]; ground = (cls[m] == 2)
x0, y0 = xyz[:, 0].min(), xyz[:, 1].min()

best = None
for i in range(int((xyz[:, 0].max() - x0) // W)):
    for j in range(int((xyz[:, 1].max() - y0) // W)):
        w = (xyz[:, 0] >= x0 + i * W) & (xyz[:, 0] < x0 + (i + 1) * W) & (xyz[:, 1] >= y0 + j * W) & (xyz[:, 1] < y0 + (j + 1) * W)
        if w.sum() < 100000: continue
        nonground = 1 - ground[w].mean()
        score = nonground * (np.percentile(xyz[w, 2], 95) - np.percentile(xyz[w, 2], 5))   # objects x relief
        print(f"window ({i},{j}): {w.sum():>8,} pts, non-ground {nonground:.2f}, relief {np.percentile(xyz[w,2],95)-np.percentile(xyz[w,2],5):.1f} m")
        if best is None or score > best[0]: best = (score, i, j, w)
_, i, j, w = best
print("chosen window", (i, j))
idx = np.where(w)[0]
# thin: keep at most 2 points per m^2 by random subsampling to the target count
target = int(2 * W * W)
if len(idx) > target:
    idx = np.random.default_rng(0).choice(idx, target, replace=False)
print(f"points kept: {len(idx):,} (non-ground share {1 - ground[idx].mean():.2f})")
write_las(dst, xyz[idx], ground[idx])
