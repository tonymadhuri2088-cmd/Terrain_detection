"""Where are the mistakes? For four hard datasets: error map of plain PMF, error map of PMF+MRF, and the DTM difference
(PMF+MRF terrain minus terrain built from the reference ground points). Settings = main.py defaults."""
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from lasio import read_txt, read_las
from filters import remove_outliers, pmf, icm_refine
from dtm import build_dtm

DATA = [("samp11 (steep hillside, buildings)", "data/reference/samp11.txt"), ("samp41", "data/reference/samp41.txt"),
        ("samp53 (MRF loses here)", "data/reference/samp53.txt"), ("USGS forest tile", "data/usgs/tile_crop.las")]
fig, axes = plt.subplots(len(DATA), 3, figsize=(16, 4.6 * len(DATA)))
cmap = ListedColormap(["#d9d9d9", "#d62728", "#1f77b4"])      # correct, object kept as ground (type II), ground removed (type I)
for r, (title, path) in enumerate(DATA):
    xyz, ref = (read_txt if path.endswith(".txt") else read_las)(path); keep = remove_outliers(xyz); xyz, ref = xyz[keep], ref[keep]
    g_p, terr = pmf(xyz, cell=1.0, max_window=33.0, slope=0.15)
    g_m = icm_refine(xyz, g_p, terr, sigma=0.2, beta=0.1, rounds=5)
    for c, (nm, g) in enumerate((("plain PMF", g_p), ("PMF + MRF", g_m))):
        err = np.where(g & ~ref, 1, np.where(~g & ref, 2, 0))
        o = np.argsort(err)                                            # draw mistakes on top
        axes[r, c].scatter(xyz[o, 0], xyz[o, 1], c=err[o], cmap=cmap, vmin=0, vmax=2, s=1.2)
        axes[r, c].set_title(f"{title}\n{nm}: red = object kept as ground ({(err==1).mean()*100:.1f}%), blue = ground removed ({(err==2).mean()*100:.1f}%)", fontsize=9)
        axes[r, c].set_aspect("equal"); axes[r, c].tick_params(labelsize=7)
    b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0))
    diff = (build_dtm(xyz[g_m], 1.0, b)[0] - build_dtm(xyz[ref], 1.0, b)[0])
    im = axes[r, 2].imshow(diff, origin="lower", cmap="RdBu_r", vmin=-2, vmax=2, extent=[b[0], b[2], b[1], b[3]])
    axes[r, 2].set_title(f"{title}\nterrain difference vs reference ground (m); RMSE {np.sqrt(np.mean(diff[5:-5,5:-5]**2)):.2f} m", fontsize=9); axes[r, 2].tick_params(labelsize=7)
    plt.colorbar(im, ax=axes[r, 2], fraction=0.046)
plt.tight_layout(); plt.savefig("results/error_maps_regenerated.png", dpi=90); print("saved results/error_maps_regenerated.png  (the archived final-results folder is protected)")
