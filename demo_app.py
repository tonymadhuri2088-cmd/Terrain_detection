"""Live demo UI.   Run:  streamlit run demo_app.py
Pick an ISPRS sample (or upload a .las/.laz/.txt), press Run: the agent classifies ground vs non-ground,
compares with PMF and the slope filter, builds the 1 m DTM and lets you download classified.las / dtm.tif."""
import os, tempfile, time
from dataclasses import fields
import numpy as np, streamlit as st, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lasio import read_las_full, read_txt, write_las
from pipeline import Config, classify
from dtm import build_dtm, save_geotiff
from evaluate import metrics
from filters import pmf, slope_filter

st.set_page_config(page_title="Terrain (DTM) Extraction from LiDAR", page_icon="🏔️", layout="wide")
st.markdown("""<style>
.block-container{padding-top:1.4rem;max-width:1400px}
.hero{background:#13232B;border-radius:12px;padding:20px 28px;margin-bottom:14px}
.hero small{color:#7FD1AE;font-weight:700;letter-spacing:.08em}
.hero h1{color:#fff;margin:2px 0 4px 0;font-size:2rem}
.hero p{color:#C9D6D2;margin:0}
.card{background:#EEF3F0;border-radius:10px;padding:14px 16px;text-align:center}
.card b{display:block;font-size:1.9rem;color:#2F7D5B}
.card span{color:#13232B;font-size:.85rem}
</style>""", unsafe_allow_html=True)
st.markdown("""<div class="hero"><small>CS321 · GDA COURSE PROJECT 30</small>
<h1>Terrain (DTM) Extraction from LiDAR</h1>
<p>PMF initialisation + 5-round probabilistic MRF/ICM terrain agent</p>
<p style="margin-top:8px;color:#7FD1AE;font-size:.75rem;font-weight:700">TEAM MEMBERS</p><p style="color:#fff"><b>Tony Madhuri</b></p><p style="color:#fff"><b>Aravind Reddy</b></p><p style="color:#fff"><b>Krrish Shandilya</b></p><p style="color:#fff"><b>Vineet Sinha</b></p></div>""", unsafe_allow_html=True)

d = Config()
with st.sidebar:
    st.header("Input")
    samples = sorted(f for f in os.listdir("data/reference") if f.endswith(".txt")) if os.path.isdir("data/reference") else []
    pick = st.selectbox("ISPRS sample", samples, index=samples.index("samp11.txt") if "samp11.txt" in samples else 0)
    up = st.file_uploader("...or upload LAS / LAZ / ISPRS txt", type=["las", "laz", "txt"])
    st.header("Agent settings")
    rounds = st.slider("Rounds (estimate terrain, relabel)", 1, 8, d.rounds)
    sigma = st.slider("Ground noise sigma (m)", 0.05, 0.6, float(d.sigma), 0.05)
    beta = st.slider("Neighbour weight beta", 0.0, 1.0, float(d.beta), 0.05)
    cell = st.select_slider("DTM cell size (m)", [0.5, 1.0, 2.0], value=float(d.cell))
    compare = st.checkbox("Compare with PMF and slope filter", True)
    go = st.button("Run", type="primary", width="stretch")

@st.cache_data(show_spinner=False)
def load(path, upname, data):
    if upname:
        p = os.path.join(tempfile.mkdtemp(), upname); open(p, "wb").write(data); path = p
    if path.lower().endswith(".txt"): return read_txt(path)
    r = read_las_full(path); return r["xyz"], r["ref"]

if go:
    path = os.path.join("data/reference", pick)
    with st.spinner("Loading points..."):
        xyz, ref = load(path, up.name if up else None, up.getvalue() if up else None)
    cfg = Config(rounds=rounds, sigma=sigma, beta=beta, cell=cell).validate()
    t0 = time.perf_counter(); ground, info = classify(xyz, cfg); t_agent = time.perf_counter() - t0
    res = {"Agent (ours)": ground}
    if compare:
        ok = np.isfinite(xyz).all(1)
        for nm, fn in (("PMF (Zhang 2003)", lambda a: pmf(a, cell=cfg.cell, max_window=cfg.max_window, slope=cfg.pmf_slope)[0]),
                       ("Slope filter (Vosselman 2000)", slope_filter)):
            g = fn(xyz[ok]); full = np.zeros(len(xyz), bool); full[np.where(ok)[0][g]] = True; res[nm] = full
    gx = xyz[ground]; fin = np.isfinite(xyz[:, :2]).all(1)
    bounds = (*xyz[fin, :2].min(0), *xyz[fin, :2].max(0))
    dtm, origin, _ = build_dtm(gx, cfg.cell, bounds, return_info=True)
    st.session_state.out = dict(xyz=xyz, ref=ref, res=res, dtm=dtm, origin=origin, bounds=bounds, ground=ground, info=info, t=t_agent, cfg=cfg, name=up.name if up else pick)

o = st.session_state.get("out")
if not o:
    st.info("Choose a sample in the sidebar and press **Run**. Try rounds = 1 and then 5 to see why the repeated estimate-and-relabel loop matters.")
    st.stop()

xyz, ref, res, ground = o["xyz"], o["ref"], o["res"], o["ground"]
st.subheader(f"{o['name']} · {len(xyz):,} points · {int(ground.sum()):,} ground · agent runtime {o['t']:.2f} s")
if ref is not None:
    M = {k: metrics(v, ref) for k, v in res.items()}
    best = M["Agent (ours)"]
    c = st.columns(4)
    for col, (lab, key) in zip(c, (("F1", "f1"), ("Precision", "precision"), ("Recall", "recall"), ("Total error", "total"))):
        col.markdown(f'<div class="card"><b>{best[key]*100:.1f} %</b><span>{lab} (agent)</span></div>', unsafe_allow_html=True)
    st.write("")
    if len(M) > 1:
        import pandas as pd
        df = pd.DataFrame([{"Method": k, "F1 %": v["f1"]*100, "Precision %": v["precision"]*100, "Recall %": v["recall"]*100,
                            "Type I %": v["type1"]*100, "Type II %": v["type2"]*100, "Total error %": v["total"]*100} for k, v in M.items()]).set_index("Method").round(2)
        st.dataframe(df, width="stretch")
        st.caption("Demo numbers are for this one sample at the chosen settings. The held-out (leave-one-sample-out) result over 15 samples is PMF 94.66 vs agent 96.12 F1.")

@st.cache_data(show_spinner=False)
def rounds_curve(name, sigma, beta, cell, _xyz, _ref):
    out = []
    for r in range(1, 9):
        g, _ = classify(_xyz, Config(rounds=r, sigma=sigma, beta=beta, cell=cell).validate())
        out.append(metrics(g, _ref)["f1"] * 100)
    return out

t1, t2, t3, t5, t4 = st.tabs(["Classification", "Error map", "DTM", "Why 5 rounds?", "Downloads"])
def scat(ax, mask, title):
    ax.scatter(xyz[~mask, 0], xyz[~mask, 1], s=1, c="#3E8E5B", label="non-ground"); ax.scatter(xyz[mask, 0], xyz[mask, 1], s=1, c="#8B5A2B", label="ground")
    ax.set_title(title); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
with t1:
    n = len(res) + (1 if ref is not None else 0)
    fig, ax = plt.subplots(1, n, figsize=(5.2 * n, 5.2))
    ax = np.atleast_1d(ax); i = 0
    if ref is not None: scat(ax[i], ref.astype(bool), "Reference (labelled ground)"); i += 1
    for k, v in res.items(): scat(ax[i], v, k); i += 1
    ax[0].legend(markerscale=8, loc="lower left"); plt.tight_layout(); st.pyplot(fig); plt.close(fig)
with t2:
    if ref is None: st.write("No reference labels in this input, so no error map.")
    else:
        fig, ax = plt.subplots(1, len(res), figsize=(5.2 * len(res), 5.2)); ax = np.atleast_1d(ax)
        for a, (k, v) in zip(ax, res.items()):
            r = ref.astype(bool); a.scatter(xyz[:, 0], xyz[:, 1], s=1, c="#DDDDDD")
            for m, col, lab in ((v & r, "#2F7D5B", "correct ground"), (r & ~v, "#D9534F", "missed ground (Type II)"), (v & ~r, "#1F4E9D", "object kept as ground (Type I)")):
                a.scatter(xyz[m, 0], xyz[m, 1], s=1.5 if col != "#2F7D5B" else 0.3, c=col, label=lab if k == "Agent (ours)" else None)
            a.set_title(k); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
        ax[0].legend(markerscale=7, loc="lower left", fontsize=8); plt.tight_layout(); st.pyplot(fig); plt.close(fig)
with t3:
    b = o["bounds"]; fig, ax = plt.subplots(1, 2, figsize=(11, 5))
    s_ = ax[0].scatter(xyz[:, 0], xyz[:, 1], c=xyz[:, 2], s=1, cmap="terrain"); ax[0].set_title("Raw surface (buildings and trees included)"); plt.colorbar(s_, ax=ax[0]); ax[0].set_aspect("equal")
    im = ax[1].imshow(o["dtm"], origin="lower", cmap="terrain", extent=[b[0], b[2], b[1], b[3]]); ax[1].set_title(f"Extracted DTM, {o['cfg'].cell:g} m bare earth"); plt.colorbar(im, ax=ax[1])
    plt.tight_layout(); st.pyplot(fig); plt.close(fig)
with t5:
    if ref is None: st.write("Needs reference labels to score each round.")
    else:
        import pandas as pd
        c = o["cfg"]
        with st.spinner("Running 1 to 8 rounds..."):
            f1s = rounds_curve(o["name"], c.sigma, c.beta, c.cell, xyz, ref)
        df = pd.DataFrame({"Agent F1 %": f1s}, index=pd.Index(range(1, 9), name="Rounds of estimate-and-relabel"))
        if "PMF (Zhang 2003)" in M: df["PMF alone F1 %"] = M["PMF (Zhang 2003)"]["f1"] * 100
        st.line_chart(df, y_label="F1 %")
        st.caption("Round 1 is a single pass. Each further round re-estimates the terrain from the new ground labels, which is where the gain comes from (the neighbour term adds nothing). One sample only; the held-out result over 15 samples is on the slides.")
with t4:
    od = tempfile.mkdtemp(); las = os.path.join(od, "classified.las"); tif = os.path.join(od, "dtm.tif")
    write_las(las, xyz, ground); save_geotiff(tif, o["dtm"], o["origin"], tags=dict(method="linear+nearest"))
    c1, c2 = st.columns(2)
    c1.download_button("Download classified.las (class 2 = ground)", open(las, "rb").read(), "classified.las", width="stretch")
    c2.download_button("Download dtm.tif (GeoTIFF, NoData -9999)", open(tif, "rb").read(), "dtm.tif", width="stretch")
    st.json(o["info"]["seconds"], expanded=False)
