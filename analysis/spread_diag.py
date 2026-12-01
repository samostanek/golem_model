"""Within-Session Monte Carlo spread on the repeat recipe (#55105-#55118), 0D model (README 2026-12-01/02, Agent A).

Runs the repeat recipe with the same draws as gm/montecarlo.run_many, records each copy's draws (f_imp and C_tau
log factors, bank reach, quench flux) and outcome (Ip max, Ip at 20 ms, end reason, q_min, shift), and compares the
spread of the copies that burn through with the measured long repeats.

    python analysis/spread_diag.py [--n 240] [--set name=value ...] [--json out.json]
    --zero f_imp|C_tau|bank|position   switch one source of spread off (repeatable)
"""
import json
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import calibrate as c                     # noqa: E402
from gm.montecarlo import spread_params  # noqa: E402
from gm.simulate import run              # noqa: E402

LONG_MS = 10.0     # a copy that burns through (stage scatter's failure line)


def measured():
    rows = []
    for k in c.REPEATS:
        s = c.load(k)
        t, ip = s.signal("Ip")
        rows.append((k, s.duration_ms, ip.max() / 1e3, float(np.interp(0.020, t, ip)) / 1e3))
    return rows


def one(args):
    P, seed, zero = args
    rng = np.random.default_rng(seed)
    sc = c.repeat_scenario()
    Pi = spread_params(P, rng, P.plasma.f_imp_sigma)
    zf = float(np.log(Pi.plasma.f_imp / P.plasma.f_imp)) + Pi.plasma.f_imp_shot_z
    zc = float(np.log(Pi.plasma.C_tau / P.plasma.C_tau))
    b = float(1 + rng.normal(0, 0.02))
    if "f_imp" in zero:
        Pi, zf = Pi.updated(f_imp=P.plasma.f_imp, f_imp_shot_z=0.0), 0.0
    if "C_tau" in zero:
        Pi, zc = Pi.updated(C_tau=P.plasma.C_tau), 0.0
    if "bank" in zero:
        b = 1.0
    if "position" in zero:
        Pi = Pi.updated(c_shift=0.0)
    r = run(replace(sc, bank_reach=sc.bank_reach * b), Pi, h=c.H, rng=rng)
    t, ip = r.t, r.traces["Ip"]
    te = r.t_end if r.t_end else t[-1]
    alive20 = te > 0.020
    k = (t >= (r.t_start or 0)) & (t <= te)
    return {"seed": seed, "zf": zf, "zc": zc, "bank": b, "dur": r.duration_ms, "end": r.end_reason,
            "ipmax": float(ip[k].max() / 1e3) if r.t_start is not None and k.any() else 0.0,
            "ip20": float(np.interp(0.020, t, ip) / 1e3) if alive20 else None,
            "qmin": r.summary.get("q_min"), "shift_end": float(r.traces["shift"][k][-1]) if k.any() else None,
            "shift20": float(np.interp(0.020, t, r.traces["shift"])) if alive20 else None,
            "q20": float(np.interp(0.020, t, r.traces["q"])) if alive20 else None,
            "ne20": float(np.interp(0.020, t, r.traces["ne"])) if alive20 else None,
            "Te20": float(np.interp(0.020, t, r.traces["Te"])) if alive20 else None}


def pct(x, q=(10, 50, 90)):
    x = np.array([v for v in x if v is not None], float)
    return [round(float(np.percentile(x, p)), 2) for p in q] if len(x) else None


def summary(rows):
    d = np.array([r["dur"] for r in rows])
    lng = [r for r in rows if r["dur"] >= LONG_MS]
    ends = {}
    for r in lng:
        ends[r["end"]] = ends.get(r["end"], 0) + 1
    return {"n": len(rows), "fail_frac": round(float(np.mean(d < LONG_MS)), 3), "n_long": len(lng),
            "ipmax_p10_50_90": pct([r["ipmax"] for r in lng]), "ip20_p10_50_90": pct([r["ip20"] for r in lng]),
            "dur_long_p10_50_90": pct([r["dur"] for r in lng]),
            "qa2_frac_long": round(sum(1 for r in lng if r["end"].startswith("q(a)")) / max(len(lng), 1), 3),
            "ends_long": dict(sorted(ends.items(), key=lambda kv: -kv[1]))}


def main():
    a = sys.argv[1:]
    n = int(a[a.index("--n") + 1]) if "--n" in a else 240
    zero = [a[i + 1] for i, x in enumerate(a) if x == "--zero"]
    sets = dict(a[i + 1].split("=") for i, x in enumerate(a) if x == "--set")
    P = c.repeat_params(c.params().updated(hazard_lowq=0.0, **{k: float(v) for k, v in sets.items()}))
    with Pool(8) as pool:
        rows = pool.map(one, [(P, 5000 + i, zero) for i in range(n)], chunksize=4)
    m = measured()
    ml = [r for r in m if r[1] >= 30]
    out = {"set": sets, "zero": zero, "model": summary(rows),
           "measured_long": {"n": len(ml), "ipmax_p10_50_90": pct([r[2] for r in ml]), "ip20_p10_50_90": pct([r[3] for r in ml])}}
    lng = [r for r in rows if r["dur"] >= LONG_MS]
    if lng:
        X = np.array([[r["zf"], r["zc"], r["bank"]] for r in lng])
        y = np.array([r["ipmax"] for r in lng])
        y20 = np.array([r["ip20"] if r["ip20"] is not None else np.nan for r in lng])
        ok = ~np.isnan(y20)
        corr = {}
        for j, name in enumerate(("zf", "zc", "bank")):
            if np.std(X[:, j]) > 0:
                corr[name] = [round(float(np.corrcoef(X[:, j], y)[0, 1]), 2),
                              round(float(np.corrcoef(X[ok, j], y20[ok])[0, 1]), 2) if ok.sum() > 3 else None]
        out["corr_with_ipmax_ip20"] = corr
        # linear decomposition of Var(Ip max) over the draws
        A = np.column_stack([np.ones(len(y)), X])
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        out["ipmax_linear_coef_per_unit"] = {"const": round(float(coef[0]), 2), "zf": round(float(coef[1]), 2),
                                             "zc": round(float(coef[2]), 2), "bank": round(float(coef[3]), 2)}
        out["ipmax_resid_sd"] = round(float(np.std(y - A @ coef)), 2)
        out["ipmax_sd"] = round(float(np.std(y)), 2)
    print(json.dumps(out, indent=1))
    if "--json" in a:
        Path(a[a.index("--json") + 1]).write_text(json.dumps({"summary": out, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
