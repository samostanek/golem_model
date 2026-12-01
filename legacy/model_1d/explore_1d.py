"""Compare the 1D plasma (gm/plasma1d.py) with the 0D one on the stage-plasma shots (round 4, 2026-11-30).

  venv/bin/python explore_1d.py                      # 0D, 1D with the 0D energy balance, 1D with T(r) transport
  venv/bin/python explore_1d.py --set Te_edge=1 chi_shape=3 --only 1d
Per shot: Ip and U_loop misfit in the ramp-up (start to start + 20 ms) and after it, and the values at 5 ms.
Terminations are off (calibrate.NO_END), as in stage plasma. Reads cached shots only.
"""
import argparse
from multiprocessing import Pool

import numpy as np

import calibrate as C
from gm.params import default_params
from gm.simulate import run

VARIANTS = {"0d": {"plasma_model": 0}, "1d_T0D": {"plasma_model": 1, "profile_1d": 0},
            "1d": {"plasma_model": 1, "profile_1d": 1}}


def one(args):
    n, over = args
    P = default_params().updated(**over)
    s = C.load(n)
    sc, _ = C.as_run(s, C.scenario_of(s))
    res = run(sc, C.shot_params(P, n), h=C.H, overrides=C.NO_END)
    t = res.t
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = C.plasma_start(s), s.t_end - 1e-3
    ramp = (t >= t0) & (t <= min(t0 + 0.020, t1))
    late = (t > t0 + 0.020) & (t <= t1)
    e_ip = res.traces["Ip"] - np.interp(t, tp, ip)
    e_u = res.traces["U_loop"] - np.interp(t, tu, u)
    rms = lambda e, k: float(np.sqrt(np.mean(e[k] ** 2))) if k.any() else float("nan")
    i5 = np.searchsorted(t, t0 + 0.005)
    return {"shot": n, "ip_ramp": rms(e_ip, ramp) / 1e3, "u_ramp": rms(e_u, ramp), "ip_late": rms(e_ip, late) / 1e3,
            "u_late": rms(e_u, late), "ip5": res.traces["Ip"][i5] / 1e3, "ip5_m": float(np.interp(t[i5], tp, ip)) / 1e3,
            "u5": res.traces["U_loop"][i5], "u5_m": float(np.interp(t[i5], tu, u)), "li5": res.traces["li"][i5],
            "start": (res.t_start or np.nan) * 1e3, "start_m": t0 * 1e3}


def table(name, rows):
    print(f"\n== {name}")
    print(" shot   Ip ramp  U ramp  Ip late U late | Ip5 mod/meas  U5 mod/meas  li5 | start mod/meas")
    for r in rows:
        print(f"{r['shot']:6d}  {r['ip_ramp']:6.2f}  {r['u_ramp']:6.2f}  {r['ip_late']:6.2f}  {r['u_late']:5.2f} |"
              f" {r['ip5']:5.2f}/{r['ip5_m']:5.2f}  {r['u5']:5.2f}/{r['u5_m']:5.2f}  {r['li5']:4.2f} |"
              f" {r['start']:5.2f}/{r['start_m']:5.2f}")
    med = {k: float(np.nanmedian([r[k] for r in rows])) for k in ("ip_ramp", "u_ramp", "ip_late", "u_late")}
    print(f"median  {med['ip_ramp']:6.2f}  {med['u_ramp']:6.2f}  {med['ip_late']:6.2f}  {med['u_late']:5.2f}")
    return med


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[], help="name=value overrides for the 1D variants")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--shots", nargs="*", type=int, default=list(C.PLASMA_SHOTS))
    a = ap.parse_args()
    extra = {k: float(v) for k, v in (kv.split("=") for kv in a.set)}
    out = {}
    with Pool(8) as pool:
        for name, over in VARIANTS.items():
            if a.only and name not in a.only:
                continue
            o = dict(over, **(extra if over["plasma_model"] == 1 else {}))
            out[name] = table(name, pool.map(one, [(n, o) for n in a.shots]))
    return out


if __name__ == "__main__":
    main()
