"""Downstream metric: accuracy of the DTM built from PREDICTED ground vs a DTM built from the REFERENCE ground points
(1 m grid, 5 m border ignored). Uses the configuration chosen by the held-out protocol for each sample.
Caveat: the reference DTM is itself interpolated from the labelled ground points, so this measures agreement with the
labelled ground, not absolute terrain truth."""
import json, sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from lasio import read_txt
from filters import remove_outliers, pmf
from agent import refine
from dtm import build_dtm
from evalkit import NAMES
import protocols

def labels_for(name, cfg):
    xyz, ref = read_txt(f"data/reference/{name}.txt"); keep = remove_outliers(xyz); xc = xyz[keep]; idx = np.where(keep)[0]
    g = pmf(xc, cell=cfg["pmf"][0], max_window=cfg["pmf"][1], slope=cfg["pmf"][2])[0]
    if cfg["rounds"] > 0:
        _, nb = cKDTree(xc[:, :2]).query(xc[:, :2], k=9); nb = nb[:, 1:]
        opts = {k: v for k, v in cfg.items() if k not in ("pmf", "sigma", "beta", "rounds")}
        g = refine(xc, g, nb, sigma=cfg["sigma"], beta=cfg["beta"], rounds=cfg["rounds"], **opts)
    full = np.zeros(len(xyz), bool); full[idx[g]] = True
    return xyz, ref, full

def dtm_errors(xyz, ref, pred):
    b = (*xyz[:, :2].min(0), *xyz[:, :2].max(0))
    a, _ = build_dtm(xyz[pred], 1.0, b); r, _ = build_dtm(xyz[ref], 1.0, b)
    e = (a - r)[5:-5, 5:-5]; e = e[np.isfinite(e)]
    return dict(rmse=float(np.sqrt(np.mean(e ** 2))), mae=float(np.mean(np.abs(e))), p95=float(np.percentile(np.abs(e), 95)), over1m=float(np.mean(np.abs(e) > 1.0) * 100), bias=float(e.mean()))

if __name__ == "__main__":
    out = []
    for label, run, method in (("PMF", "baseline_v1", "PMF"), ("agent (baseline)", "baseline_v1", "agent"), ("agent A2 adapt 0.5", "A2_adapt_0.5", "agent")):
        sel = protocols.protocol(protocols.load(run), method, "LOSO")
        for _, row in sel.iterrows():
            xyz, ref, pred = labels_for(row["sample"], json.loads(row.cfg)); out.append(dict(method=label, sample=row["sample"], **dtm_errors(xyz, ref, pred)))
    D = pd.DataFrame(out); D.to_csv("runs/dtm_eval_loso.csv", index=False)
    S = D.groupby("method")[["rmse", "mae", "p95", "over1m", "bias"]].agg(["mean"]).round(3); print(S.to_markdown())
    piv = D.pivot(index="sample", columns="method", values="rmse")
    from scipy.stats import wilcoxon
    for m in ("agent A2 adapt 0.5", "PMF"):
        d = piv[m] - piv["agent (baseline)"]; print(f"RMSE {m} minus baseline agent: mean {d.mean():+.3f} m, better on {int((d<0).sum())}/15, Wilcoxon p={wilcoxon(d).pvalue:.3f}")
