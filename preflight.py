"""Run before recording:  python preflight.py   (run_demo.bat does it for you)
Checks packages, sample data and that the agent still gives the expected numbers on samp11."""
import importlib, os, sys
ok = True
def row(good, msg):
    global ok; ok &= bool(good); print(("  OK    " if good else "  FAIL  ") + msg)
print("Pre-flight check")
for m in ("numpy", "scipy", "matplotlib", "pandas", "laspy", "rasterio", "streamlit"):
    try: importlib.import_module(m); row(True, f"package {m}")
    except Exception as e: row(False, f"package {m}: {e}  ->  python -m pip install {m}")
row(os.path.isfile("data/reference/samp11.txt"), "data/reference/samp11.txt present")
row(os.path.isfile("demo_app.py"), "demo_app.py present")
try:
    from lasio import read_txt; from pipeline import Config, classify; from evaluate import metrics
    xyz, ref = read_txt("data/reference/samp11.txt"); g, _ = classify(xyz, Config())
    f1 = metrics(g, ref)["f1"]
    row(abs(f1 - 0.9146) < 0.005, f"agent F1 on samp11 = {f1:.4f} (expected about 0.9146)")
except Exception as e: row(False, f"pipeline run failed: {e}")
print("\nAll good: start recording." if ok else "\nFix the FAIL lines above first.")
sys.exit(0 if ok else 1)
