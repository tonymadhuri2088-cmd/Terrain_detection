from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
OUT = "submission/AD24B1036_Terrain_DTM_Extraction_from_LiDAR_Info.pdf"
B = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=12.2, spaceAfter=1.5)
H = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.5, leading=12.5, spaceBefore=4, spaceAfter=1, textColor=colors.HexColor("#1f4e79"))
T = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=14, leading=16.5, spaceAfter=1)
S = ParagraphStyle("s", fontName="Helvetica", fontSize=10, leading=12.2, spaceAfter=3, textColor=colors.HexColor("#333333"))
C = ParagraphStyle("c", fontName="Helvetica", fontSize=10, leading=11.5)
CB = ParagraphStyle("cb", parent=C, fontName="Helvetica-Bold")
d = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=1.1*cm, bottomMargin=1.0*cm)
p = lambda t, s=B: Paragraph(t, s)
rows = [[p("Method (held-out, 15 ISPRS samples)", CB), p("F1", CB), p("Type I", CB), p("Type II", CB), p("Total err.", CB)],
        [p("Slope filter (Vosselman, 2000)", C), p("90.4 %", C), p("7.6 %", C), p("23.4 %", C), p("11.5 %", C)],
        [p("PMF, tuned (Zhang et al., 2003)", C), p("94.7 %", C), p("5.3 %", C), p("9.4 %", C), p("6.5 %", C)],
        [p("<b>Ours: PMF + 5-round MRF/ICM agent</b>", C), p("<b>96.1 %</b>", C), p("<b>4.0 %</b>", C), p("<b>6.4 %</b>", C), p("<b>4.9 %</b>", C)]]
t = Table(rows, colWidths=[7.4*cm, 2.3*cm, 2.3*cm, 2.3*cm, 3.2*cm])
t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#dde8f3")),
    ("BACKGROUND", (0,3), (-1,3), colors.HexColor("#eef6ea")), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 1.5), ("BOTTOMPADDING", (0,0), (-1,-1), 1.5)]))
img = Image("docs/figures/fig01_architecture.png", width=17.5*cm, height=17.5*cm*703/1541)
st = [p("Terrain (DTM) Extraction from LiDAR - Project 30 (AD301, AI Course Project)", T),
 p("Name: Aravind Reddy &nbsp;|&nbsp; Roll no.: AD24B1036 &nbsp;|&nbsp; Individual project (team size 1)", S),
 p("Problem statement", H),
 p("Airborne LiDAR returns hit buildings, trees and ground alike. Flood modelling, planning and road design need the bare-earth surface (DTM), so each point must be classified as ground or non-ground, reliably on flat, steep and built-up terrain, and the ground turned into a DTM."),
 p("Objectives", H),
 p("(1) Classify LAS/LAZ points into ground and non-ground; (2) produce a 1 m GeoTIFF DTM, a classified LAS and a visual; (3) compare methods with precision, recall, F1, Type I/II error and run time; (4) validate honestly on held-out data."),
 p("Novelty / key contribution", H),
 p("A probabilistic reasoning agent on top of PMF: it estimates the terrain under every point from the points currently believed to be ground, scores each point with a Gaussian ground model against a flat object prior plus a Potts neighbour term, solves the labels by ICM and <b>repeats the estimate-and-relabel loop for 5 rounds</b>. Justification: leave-one-sample-out F1 +1.46 points over tuned PMF (95 % CI +0.36 to +2.78; better on 10 of 15 samples; Wilcoxon p = 0.026); ablation shows the gain comes from re-estimating the terrain, not from the neighbour term. Six further variants were tested under pre-registered rules and rejected; limitations are documented."),
 p("Proposed method (agent architecture)", H), img,
 p("Key results (ISPRS Filtertest, 15 labelled samples, leave-one-sample-out)", H), t,
 p("Real USGS 3DEP tile (125,000 points): DTM RMSE against a DTM from vendor ground points 0.23 m vs 0.26 m (PMF), which is agreement, not absolute accuracy. 27 tests pass; about 0.6 s for 38,000 points, 7 s for 320,000 points.", B),
 p("Tools, technologies and datasets", H),
 p("Python 3.10, NumPy, SciPy (KD-tree, Delaunay, morphology), laspy, rasterio, Matplotlib. Datasets: ISPRS Filtertest (Sithole and Vosselman, 2003; 15 labelled samples) and a USGS 3DEP LAZ tile (San Francisco, 2018); synthetic scenes for known-truth tests. Own implementation of PMF, slope filter and agent.")]
d.build(st)
