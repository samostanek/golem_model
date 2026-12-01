"""Can the Monte Carlo rank the flat-top variants? (README 2026-12-01/02, Agent A)

For the Ki and second-AE-Techron what-ifs of build_flattop.py (WHATIF keys), refits the feed-forward on the nominal
model as build_flattop.whatif_job does, then runs N Monte Carlo copies of each with the SAME seed (common random
numbers: copy i of every variant has the same confinement, impurity, bank, quench-flux and hazard draws), and compares
the copies that complete the flat top: the flat top's peak-to-peak (flat_pp_pct) and its rms about its own mean
(flat_dev_pct), per variant and paired against the reference key (copy by copy).

    python analysis/rank_mc.py [--n 120] [--keys A0,A3,A4,B0,B1] [--ref A0] [--json out.json]
    RANK_FITTED=<path to a fitted.json> to run on other constants (e.g. a backup)
"""
import json
import os
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if os.environ.get("RANK_FITTED"):
    import gm.params
    gm.params.FITTED = Path(os.environ["RANK_FITTED"])
import build_flattop as bf                      # noqa: E402
from gm.commandline import parse               # noqa: E402
from gm.montecarlo import run_many             # noqa: E402
from gm.trapezoid import fit_feed_forward, metrics   # noqa: E402

SEED = 4242


def job(args):
    spec, n = args
    key, group, label, wall, tgt, kp, ki, kis, g = spec
    Pw = bf.WALLS[wall].updated(amp_gain_A_per_V=bf.WALLS[wall].machine.amp_gain_A_per_V * g)
    knots = bf.KLM if wall == "median" else bf.KL130
    pe = {"ki_scale": kis} if kis != 1.0 else None
    o = fit_feed_forward(tgt, knots, version="1.3.0", kp=kp, ki=ki, limit=7200, overrides={"c_shift": 0},
                         record_ms=bf.REC, w_flat=bf.W_FLAT, max_nfev=60, pinned={**bf.PIN, 2: bf.AID / g}, P=Pw,
                         ich=bf.ich(wall), pid_extra=pe)
    sc = replace(parse(o["command"], **(pe or {})), record_ms=bf.REC)
    runs = run_many(sc, n, Pw, seed=SEED, h=bf.H)
    per = []
    for r in runs:
        ok = (r.t_start is not None and (r.summary.get("Ip_max_kA") or 0) >= 1.0
              and (r.t_end is None or r.t_end * 1e3 >= tgt[3]))
        m = metrics(r, tgt) if ok else {}
        per.append({"ok": bool(ok and m.get("ok", True)), "flat_pp_pct": m.get("flat_pp_pct"),
                    "flat_dev_pct": m.get("flat_dev_pct"), "flat_mean_kA": m.get("flat_mean_kA"),
                    "end": r.end_reason})
    nom = {k: o["metrics"].get(k) for k in ("flat_pp_pct", "flat_dev_pct", "rms_pct", "flat_mean_kA")}
    return key, {"label": label, "wall": wall, "nominal": nom, "per": per}


def q(x, p):
    x = [v for v in x if v is not None]
    return round(float(np.percentile(x, p)), 2) if x else None


def main():
    a = sys.argv[1:]
    n = int(a[a.index("--n") + 1]) if "--n" in a else 120
    keys = (a[a.index("--keys") + 1] if "--keys" in a else "A0,A3,A4,B0,B1").split(",")
    ref = a[a.index("--ref") + 1] if "--ref" in a else keys[0]
    specs = [s for s in bf.WHATIF if s[0] in keys]
    with Pool(min(8, len(specs))) as pool:
        res = dict(pool.map(job, [(s, n) for s in specs]))
    rng = np.random.default_rng(0)
    out = {"n": n, "seed": SEED, "fitted": os.environ.get("RANK_FITTED", "gm/fitted.json"), "ref": ref, "variants": {}}
    R = res[ref]["per"]
    for k in keys:
        per = res[k]["per"]
        pp = [p["flat_pp_pct"] for p in per if p["ok"]]
        row = {"label": res[k]["label"], "nominal": res[k]["nominal"], "completed": round(np.mean([p["ok"] for p in per]), 3),
               "flat_pp_p10_50_90": [q(pp, 10), q(pp, 50), q(pp, 90)],
               "flat_dev_p50_90": [q([p["flat_dev_pct"] for p in per if p["ok"]], 50), q([p["flat_dev_pct"] for p in per if p["ok"]], 90)]}
        if k != ref:
            d = np.array([p["flat_pp_pct"] - r_["flat_pp_pct"] for p, r_ in zip(per, R)
                          if p["ok"] and r_["ok"] and p["flat_pp_pct"] is not None and r_["flat_pp_pct"] is not None])
            if len(d) > 5:
                boot = [np.median(rng.choice(d, len(d))) for _ in range(2000)]
                row["paired_vs_ref_flat_pp"] = {"n": int(len(d)), "median_diff": round(float(np.median(d)), 2),
                                                "ci90": [round(float(np.percentile(boot, 5)), 2), round(float(np.percentile(boot, 95)), 2)],
                                                "share_better": round(float(np.mean(d < 0)), 2)}
            # unpaired: median difference with independent bootstrap (what a non-CRN comparison would see)
            x = np.array([p["flat_pp_pct"] for p in per if p["ok"] and p["flat_pp_pct"] is not None])
            y = np.array([p["flat_pp_pct"] for p in R if p["ok"] and p["flat_pp_pct"] is not None])
            if len(x) > 5 and len(y) > 5:
                bu = [np.median(rng.choice(x, len(x))) - np.median(rng.choice(y, len(y))) for _ in range(2000)]
                row["unpaired_vs_ref_flat_pp_ci90"] = [round(float(np.percentile(bu, 5)), 2), round(float(np.percentile(bu, 95)), 2)]
        out["variants"][k] = row
    print(json.dumps(out, indent=1))
    if "--json" in a:
        Path(a[a.index("--json") + 1]).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
