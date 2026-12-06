"""Evaluation protocols applied to a grid.csv produced by evalkit.py.
 development  : the single best configuration chosen on ALL 15 samples, scored on the same 15 (optimistic; for reference only)
 fixed        : the shipped default configuration, scored on all 15 (NOT held-out: the default was chosen with all samples in view)
 LOSO         : leave-one-sample-out; the configuration is chosen on the other 14 samples
 LOSO-site    : leave-one-SITE-out (7 sites); the configuration is chosen on samples from the other sites. Stricter, because
                samples of one site share terrain and sensor settings.
Selection criterion: mean F1 over the training samples. Methods: 'PMF' (rounds = 0) and 'agent' (rounds > 0)."""
import json, sys
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
from evalkit import DEFAULT, cid, site

def load(run):
    d = pd.read_csv(f"runs/{run}/grid.csv"); d["rounds"] = d.cfg.map(lambda s: json.loads(s)["rounds"]); d["site"] = d["sample"].map(site)
    return d

def select(d, method, train_mask_fn, test_sample):
    pool = d[(d.rounds == 0) if method == "PMF" else (d.rounds > 0)]
    tr = pool[train_mask_fn(pool, test_sample)]
    best = tr.groupby("cfg").f1.mean().idxmax()
    return pool[(pool["sample"] == test_sample) & (pool.cfg == best)].iloc[0]

def protocol(d, method, kind):
    out = []
    for s in sorted(d["sample"].unique()):
        if kind == "LOSO": out.append(select(d, method, lambda p, t: p["sample"] != t, s))
        elif kind == "LOSO-site": out.append(select(d, method, lambda p, t: p.site != site(t), s))
        elif kind == "development":
            pool = d[(d.rounds == 0) if method == "PMF" else (d.rounds > 0)]; best = pool.groupby("cfg").f1.mean().idxmax()
            out.append(pool[(pool["sample"] == s) & (pool.cfg == best)].iloc[0])
        elif kind == "fixed":
            cfgs = d.cfg.unique(); want = [c for c in cfgs if json.loads(c).get("pmf") == list(DEFAULT["pmf"]) and
                                           ((method == "PMF" and json.loads(c)["rounds"] == 0) or (method != "PMF" and all(json.loads(c).get(k) == v for k, v in DEFAULT.items() if k != "pmf")
                                            and json.loads(c)["rounds"] == DEFAULT["rounds"]))]
            out.append(d[(d["sample"] == s) & (d.cfg == want[0])].iloc[0])
    return pd.DataFrame(out).reset_index(drop=True)

def paired(a, b, n_boot=10000, seed=0):
    """a - b per sample (same samples): mean diff in F1 points, bootstrap 95% CI over samples, wins/losses, Wilcoxon p."""
    diff = (a.f1.values - b.f1.values) * 100; rng = np.random.default_rng(seed)
    boots = rng.choice(diff, (n_boot, len(diff))).mean(1)
    p = wilcoxon(diff).pvalue if np.any(diff != 0) else 1.0
    return dict(mean_diff=diff.mean(), ci_lo=np.percentile(boots, 2.5), ci_hi=np.percentile(boots, 97.5), wins=int((diff > 0).sum()), losses=int((diff < 0).sum()), p=p)

def summary_row(df):
    tp, fp, fn, tn = (df[c].sum() for c in ("tp", "fp", "fn", "tn"))
    return dict(F1_mean=df.f1.mean(), F1_std=df.f1.std(), P_mean=df.precision.mean(), R_mean=df.recall.mean(),
                TypeI_mean=df.type1.mean() * 100, TypeII_mean=df.type2.mean() * 100, Total_mean=df.total.mean() * 100,
                pooled_F1=2 * tp / max(2 * tp + fp + fn, 1))

if __name__ == "__main__":
    run = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else None
    d = load(run); dB = load(base) if base else None
    rows, res = [], {}
    for kind in ("development", "fixed", "LOSO", "LOSO-site"):
        for m in ("PMF", "agent"):
            r = protocol(d, m, kind); res[(kind, m)] = r; rows.append(dict(protocol=kind, method=m, **summary_row(r)))
    T = pd.DataFrame(rows).round(4)
    lines = [f"# Run `{run}`" + (f" compared with baseline run `{base}`" if base else ""), "", "Protocol keys: `development` and `fixed` are NOT held-out (reference only); `LOSO` and `LOSO-site` are held-out.", "",
             T.to_markdown(index=False), ""]
    if dB is not None:
        lines += ["## Paired comparison with the baseline agent (same protocol, per-sample F1, in F1 points)", "", "| protocol | mean diff | 95% bootstrap CI | wins / losses (of 15) | Wilcoxon p |", "|---|---|---|---|---|"]
        for kind in ("fixed", "LOSO", "LOSO-site"):
            a = res[(kind, "agent")]; b = protocol(dB, "agent", kind); q = paired(a, b)
            lines.append(f"| {kind} | {q['mean_diff']:+.2f} | [{q['ci_lo']:+.2f}, {q['ci_hi']:+.2f}] | {q['wins']} / {q['losses']} | {q['p']:.3f} |")
        lines += ["", "(Each variant is tested with ONE pre-registered setting; p-values are not corrected for the number of variants tried.)", ""]
    for kind in ("LOSO", "LOSO-site"):
        a = res[(kind, "agent")]; lines += [f"## Per-sample results, {kind}, agent", "", a[["sample", "precision", "recall", "f1", "type1", "type2", "total", "tp", "fp", "fn", "tn"]].round(4).to_markdown(index=False), ""]
    cm = res[("LOSO", "agent")][["tp", "fp", "fn", "tn"]].sum()
    lines += ["## Confusion matrix, LOSO agent, all 15 samples pooled (points)", "", "| | pred ground | pred non-ground |", "|---|---|---|", f"| true ground | {cm.tp} | {cm.fn} |", f"| true non-ground | {cm.fp} | {cm.tn} |", ""]
    open(f"runs/{run}/report.md", "w").write("\n".join(lines)); print("\n".join(lines[:14]))
