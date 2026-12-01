import json, sys
import numpy as np
from scipy.stats import wilcoxon, binomtest
SP = sys.argv[1] if len(sys.argv) > 1 else "results/history"   # run from golem_model/legacy/model_1d/
files = {"0D": "results/validation.json", "1D r4 (start of day)": f"{SP}/validation_1d_round4.json",
         "1D r4d": f"{SP}/validation_1d_round4d.json", "1D r5 (now)": "results/validation_1d.json"}
R = {k: {r["shot"]: r for r in json.load(open(f))["rows"]} for k, f in files.items()}
def held(r): return (not r["calibration"]) and not r.get("note")
base = R["1D r5 (now)"]
def compare(a, b, key, absval=False):
    shots = [n for n in base if held(base[n]) and n in R[a] and n in R[b]
             and R[a][n].get(key) is not None and R[b][n].get(key) is not None]
    x = np.array([R[a][n][key] for n in shots]); y = np.array([R[b][n][key] for n in shots])
    if absval: x, y = np.abs(x), np.abs(y)
    d = y - x
    p = wilcoxon(d).pvalue if np.any(d != 0) else 1.0
    better = int(np.sum(d < 0)); worse = int(np.sum(d > 0))
    return f"{key:11s} n {len(shots):3d}  median {np.median(x):6.3f} -> {np.median(y):6.3f}  mean {np.mean(x):6.3f} -> {np.mean(y):6.3f}  better/worse {better}/{worse}  Wilcoxon p {p:.3f}"
for a, b in (("1D r4 (start of day)", "1D r5 (now)"), ("0D", "1D r5 (now)"), ("1D r4d", "1D r5 (now)")):
    print(f"\n{a}  ->  {b}  (held-out, paired, lower is better)")
    for key, ab in (("ip_rms_kA", False), ("u_rms_V", False), ("dt_end_ms", True)):
        print("  ", compare(a, b, key, ab))
    # failure calibration: Brier score of fail_model vs measured failure
    shots = [n for n in base if held(base[n]) and n in R[a] and R[a][n].get("fail_model") is not None and base[n].get("fail_model") is not None]
    y = np.array([base[n]["meas_ms"] < 5.0 for n in shots], float)
    for k in (a, b):
        p = np.array([R[k][n]["fail_model"] for n in shots])
        print(f"   failure Brier {k}: {np.mean((p - y) ** 2):.4f}  (n {len(shots)}, measured {y.mean():.3f}, model mean {p.mean():.3f})")

print("\nmedian paired difference (now - before; negative = now better), with bootstrap 90% interval")
rng = np.random.default_rng(0)
for a in ("1D r4 (start of day)", "0D"):
    for key, ab in (("ip_rms_kA", False), ("u_rms_V", False), ("dt_end_ms", True)):
        shots = [n for n in base if held(base[n]) and n in R[a] and R[a][n].get(key) is not None and base[n].get(key) is not None]
        x = np.array([R[a][n][key] for n in shots]); y = np.array([base[n][key] for n in shots])
        if ab: x, y = np.abs(x), np.abs(y)
        d = y - x
        bs = [np.median(rng.choice(d, len(d))) for _ in range(4000)]
        print(f"  vs {a:22s} {key:10s} median diff {np.median(d):+.3f}  90% [{np.percentile(bs, 5):+.3f}, {np.percentile(bs, 95):+.3f}]")
