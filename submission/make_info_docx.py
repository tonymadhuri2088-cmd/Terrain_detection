from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
NAVY, GREEN, GREY, LIGHT = "13232B", "2F7D5B", "5B6A70", "EEF3F0"
d = Document(); s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7)
s.left_margin = s.right_margin = Cm(1.4); s.top_margin = Cm(0.9); s.bottom_margin = Cm(0.7)
st = d.styles["Normal"]; st.font.name = "Arial"; st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial"); st.font.size = Pt(10)
st.paragraph_format.space_after = Pt(0); st.paragraph_format.space_before = Pt(0); st.paragraph_format.line_spacing = 1.05
def shade(c, fill):
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill); c._tc.get_or_add_tcPr().append(sh)
def borders(c, **kw):
    tcPr = c._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}"); v = kw.get(side)
        e.set(qn("w:val"), "single" if v else "nil")
        if v: e.set(qn("w:sz"), str(v[0])); e.set(qn("w:color"), v[1])
        b.append(e)
    tcPr.append(b)
def margins(c, top=0, bottom=0, left=100, right=100):
    tcPr = c._tc.get_or_add_tcPr(); m = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); m.append(e)
    tcPr.append(m)
def run(p, t, b=False, sz=10, col=None, i=False):
    r = p.add_run(t); r.bold = b; r.italic = i; r.font.size = Pt(sz)
    if col: r.font.color.rgb = RGBColor.from_string(col)
    return r
def table(rows, cols, widths):
    t = d.add_table(rows=rows, cols=cols); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    grid = t._tbl.tblGrid
    for j, w in enumerate(widths):
        grid.findall(qn("w:gridCol"))[j].set(qn("w:w"), str(int(w * 567)))
        for c in t.columns[j].cells: c.width = Cm(w)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    return t
def spacer(pt=3):
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = Pt(pt)
    for r in p.runs: r.font.size = Pt(1)
def section(title):
    t = table(1, 1, [18.2]); c = t.cell(0, 0); borders(c, bottom=(8, GREEN)); margins(c, 60, 40, 0, 0)
    p = c.paragraphs[0]; run(p, title.upper(), True, 10, GREEN)
def body(text_parts, cell=None, after=0):
    p = cell.paragraphs[0] if cell is not None and not cell.paragraphs[0].text else (cell.add_paragraph() if cell is not None else d.add_paragraph())
    for t, b in text_parts: run(p, t, b, 10)
    p.paragraph_format.space_after = Pt(after); return p
# banner
t = table(1, 1, [18.2]); c = t.cell(0, 0); shade(c, NAVY); margins(c, 110, 110, 260, 260)
p = c.paragraphs[0]; run(p, "AD301 · AI COURSE PROJECT 30", True, 10, "7FD1AE"); p.paragraph_format.space_after = Pt(2)
p = c.add_paragraph(); run(p, "Terrain (DTM) Extraction from LiDAR", True, 20, "FFFFFF"); p.paragraph_format.space_after = Pt(2)
p = c.add_paragraph(); run(p, "A probabilistic agent that finds the bare earth under buildings and trees", False, 10.5, "C9D6D2"); p.paragraph_format.space_after = Pt(4)
p = c.add_paragraph(); run(p, "TEAM MEMBERS", True, 8.5, "7FD1AE"); p.paragraph_format.space_after = Pt(1)
for nm, extra in (("Tony Madhuri", "   |   Roll no. AD24B1012"), ("Aravind Reddy", ""), ("Krrish Shandilya", ""), ("Vineet Sinha", "")):
    p = c.add_paragraph(); run(p, nm, True, 10, "FFFFFF"); run(p, extra, False, 10, "C9D6D2"); p.paragraph_format.space_after = Pt(0)
spacer(5)
# problem + objectives side by side
t = table(1, 2, [8.9, 9.3]); a, b = t.cell(0, 0), t.cell(0, 1)
for c in (a, b): margins(c, 0, 0, 60, 120)
run(a.paragraphs[0], "PROBLEM STATEMENT", True, 10, GREEN); a.paragraphs[0].paragraph_format.space_after = Pt(4)
body([("Airborne LiDAR returns hit buildings, trees and ground alike. Flood modelling, planning and road design need the bare-earth surface (DTM), so every point must be classified as ground or non-ground, reliably on flat, steep and built-up terrain.", False)], a)
run(b.paragraphs[0], "OBJECTIVES", True, 10, GREEN); b.paragraphs[0].paragraph_format.space_after = Pt(5)
for t_ in ("Classify LAS/LAZ points into ground and non-ground.", "Produce a 1 m GeoTIFF DTM, a classified LAS and a visual.", "Compare methods: precision, recall, F1, Type I/II error, run time.", "Validate honestly on held-out data."):
    p = b.add_paragraph(); p.paragraph_format.space_after = Pt(3); run(p, "▪ ", True, 10, GREEN); run(p, t_, False, 10)
spacer(5)
# novelty with callout
t = table(1, 2, [12.9, 5.3]); a, b = t.cell(0, 0), t.cell(0, 1); margins(a, 0, 0, 60, 160); shade(b, LIGHT); margins(b, 80, 80, 140, 140); b.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
run(a.paragraphs[0], "NOVELTY AND KEY CONTRIBUTION", True, 10, GREEN); a.paragraphs[0].paragraph_format.space_after = Pt(4)
body([("A probabilistic reasoning agent on top of PMF: it estimates the terrain under every point from the points currently believed to be ground, scores each point with a Gaussian ground model against a flat object prior plus a Potts neighbour term, solves the labels by ICM, and ", False), ("repeats this estimate-and-relabel loop for 5 rounds", True), (". Ablation shows the gain comes from re-estimating the terrain, not from the neighbour term. Six further variants were tested under pre-registered rules and rejected; limitations are documented.", False)], a)
p = b.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(p, "+1.46", True, 26, GREEN)
p = b.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(p, "F1 points over tuned PMF, held-out", True, 9.5, NAVY)
p = b.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(p, "95% CI +0.36 to +2.78 · 10 of 15 samples better · p = 0.026", False, 10, GREY)
spacer(5)
section("Proposed method: agent system architecture")
p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(8); p.add_run().add_picture("docs/figures/fig01_architecture.png", width=Cm(15.2))
section("Key results: ISPRS Filtertest, 15 labelled samples, leave-one-sample-out")
spacer(6)
rows = [("Method (held-out)", "F1", "Type I", "Type II", "Total error"), ("Slope filter (Vosselman, 2000)", "90.4 %", "7.6 %", "23.4 %", "11.5 %"), ("PMF, tuned (Zhang et al., 2003)", "94.7 %", "5.3 %", "9.4 %", "6.5 %"), ("Ours: PMF + 5-round MRF/ICM agent", "96.1 %", "4.0 %", "6.4 %", "4.9 %")]
t = table(4, 5, [7.4, 2.7, 2.7, 2.7, 2.7])
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        c = t.cell(i, j); margins(c, 40, 40, 120, 120); c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        borders(c, bottom=(4, "CFC9B6"))
        if i == 0: shade(c, NAVY); run(p, v, True, 10, "FFFFFF")
        elif i == 3: shade(c, "DCEBE1"); run(p, v, True, 10, NAVY)
        else: run(p, v, False, 10, NAVY)
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(6); run(p, "Real USGS 3DEP tile (125,000 points): DTM RMSE against a DTM from vendor ground points 0.23 m vs 0.26 m (PMF); this is agreement, not absolute accuracy. 27 tests pass; about 0.6 s for 38,000 points, 7 s for 320,000 points.", False, 10)
spacer(5)
section("Tools, technologies and datasets")
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(6); run(p, "Python 3.10, NumPy, SciPy (KD-tree, Delaunay, morphology), laspy, rasterio, Matplotlib. ", False, 10); run(p, "Data: ", True, 10); run(p, "ISPRS Filtertest (Sithole and Vosselman, 2003; 15 labelled samples), USGS 3DEP LAZ tile (San Francisco, 2018), synthetic scenes for known-truth tests. Own implementation of PMF, slope filter and agent.", False, 10)
d.save("submission/AD24B1012_Terrain_DTM_Extraction_from_LiDAR_Info.docx")
