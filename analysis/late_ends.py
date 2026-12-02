"""How the repeat recipe's long shots end: measured repeats (#55105-#55118) against Monte Carlo copies (2026-12-02).

The joint fit's goal "q(a) < 2 ends of the burnt-through copies <= 5 %" assumed that no measured repeat ended that way.
Ip alone cannot tell a q(a) < 2 end from a flux quench: both are a fast drop. This script puts the two side by side on
what is measured: end time, Ip 1 ms before the end, Bt and q_nom = 2 pi a^2 Bt / (mu0 R0 Ip) there (nominal radius;
the shift that would take q(a_eff) below 2 is 1 - sqrt(2 / q_nom)), and, for the copies, the model's end reason.

    python analysis/late_ends.py [--n 240] [--json out.json]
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

MU0 = 4e-7 * np.pi
LATE_MS, HIGH_KA = 57.0, 6.0             # "late, high-current" end: after 57 ms from above 6 kA


def q_nom(ip_A, bt):
    return 2 * np.pi * 0.085 ** 2 * bt / (MU0 * 0.40 * max(ip_A, 1.0))


def measured():
    rows = []
    for k in c.REPEATS:
        s = c.load(k)
        if s.duration_ms < 10:
            continue
        t, ip = s.signal("Ip")
        tb, bt = s.signal("Bt")
        te = s.t_end
        i1, b1 = float(np.interp(te - 1e-3, t, ip)), float(np.interp(te - 1e-3, tb, bt))
        rows.append({"shot": k, "end_ms": round(te * 1e3, 1), "ip_before_kA": round(i1 / 1e3, 2), "bt_T": round(b1, 3),
                     "q_nom": round(q_nom(i1, b1), 2)})
    return rows


def one(args):
    P, seed = args
    rng = np.random.default_rng(seed)
    sc = c.repeat_scenario()
    Pi = spread_params(P, rng, P.plasma.f_imp_sigma)
    r = run(replace(sc, bank_reach=sc.bank_reach * float(1 + rng.normal(0, 0.02))), Pi, h=c.H, rng=rng)
    if r.duration_ms < 10 or r.t_end is None:
        return None
    t, tr = r.t, r.traces
    i1 = float(np.interp(r.t_end - 1e-3, t, tr["Ip"]))
    b1 = float(np.interp(r.t_end - 1e-3, t, tr["Bt"]))
    return {"end_ms": round(r.t_end * 1e3, 1), "ip_before_kA": round(i1 / 1e3, 2), "bt_T": round(b1, 3),
            "q_nom": round(q_nom(i1, b1), 2), "reason": r.end_reason,
            "r_mm_before": round(float(np.interp(r.t_end - 1e-3, t, tr["r_mm"])), 1)}


def late_share(rows):
    k = [x for x in rows if x["end_ms"] >= LATE_MS and x["ip_before_kA"] >= HIGH_KA]
    return len(k), len(rows)


def main():
    a = sys.argv[1:]
    n = int(a[a.index("--n") + 1]) if "--n" in a else 240
    P = c.repeat_params(c.params().updated(hazard_lowq=0.0))
    with Pool() as pool:
        rows = [x for x in pool.map(one, [(P, 7000 + i) for i in range(n)], chunksize=4) if x]
    m = measured()
    by = {}
    for x in rows:
        by.setdefault(x["reason"], []).append(x)
    out = {"measured": m, "measured_late_high": late_share(m),
           "model_late_high": late_share(rows),
           "model_by_reason": {k: {"n": len(v), "end_ms_p10_50_90": np.percentile([x["end_ms"] for x in v], [10, 50, 90]).round(1).tolist(),
                                   "ip_before_kA_p50": float(np.median([x["ip_before_kA"] for x in v])),
                                   "q_nom_p50": float(np.median([x["q_nom"] for x in v])),
                                   "late_high": late_share(v)[0]} for k, v in by.items()},
           "note": f"late, high-current end: >= {LATE_MS} ms from >= {HIGH_KA} kA (1 ms before the end)"}
    print(json.dumps({k: v for k, v in out.items() if k != "measured"}, indent=1))
    for x in m:
        print("   measured", x)
    if "--json" in a:
        Path(a[a.index("--json") + 1]).write_text(json.dumps(out | {"model_rows": rows}, indent=1))


if __name__ == "__main__":
    main()
