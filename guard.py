"""Write guard for the archived baseline artefacts. Evaluation / experiment code calls check_writable(path) before writing a result file;
it refuses paths inside the protected set unless the environment variable ALLOW_PROTECTED_WRITE=1 is set (never done by any script here)."""
import os

PROTECTED = ("runs/baseline_v1", "runs/baseline_v1.log", "runs/bench_baseline.jsonl", "runs/main_v1_original.py.txt", "results/final", "baseline", "baseline-v1.bundle")

def is_protected(path):
    p = os.path.relpath(os.path.abspath(path), os.getcwd()).replace(os.sep, "/")
    return any(p == q or p.startswith(q + "/") for q in PROTECTED)

def check_writable(path):
    if is_protected(path) and os.environ.get("ALLOW_PROTECTED_WRITE") != "1":
        raise PermissionError(f"refusing to write '{path}': it belongs to the archived baseline (see guard.PROTECTED)")
    return path
