"""Explore core pre-bias with the AE Techron feed-forward, plus PID feedback.

Timeline: the FPGA window opens at the DAS trigger (t = 0). The feed-forward drives the
AE Techron positive (positive current = negative ampere-turns = core flux pushed negative)
while the primary is still open; the Bt and Ecd banks fire at T0, the bias is released, and
the PID (Kp < 0) takes over. Position waveforms are shaped from each run (gm/waveforms.py).
"""
import json
import sys
from dataclasses import replace

import numpy as np

from gm.commandline import parse
from gm.fpga import PidConfig
from gm.params import default_params
from gm.simulate import Scenario, run
from gm.waveforms import suggest

H = 25e-6
P = default_params()


def shift_pwl(text, dt_ms):
    pts = [p.split(",") for p in text.split(";")]
    out = ["0,0"] + [f"{float(t) + dt_ms:g},{v}" for t, v in pts if float(t) > 0]
    return ";".join(out)


SP = {"SP50": "0,0;4,0;6,1700;9,3800;12,4200;50,4200",
      "SP60": "0,0;4,0;6,1700;9,4200;12,5000;50,5000",
      "SP40": "0,0;4,0;6,1500;9,3000;12,3400;50,3400",
      "SP30": "0,0;4,0;6,1200;9,2200;12,2500;50,2500",
      "SP20": "0,0;4,0;6,1000;9,1500;12,1700;50,1700"}


def scenario(T0=25.0, bias=8000, ramp=(3.0, 18.0), release=4.0, U_Bt=900, U_cd=320, sp="SP50", Kp=-1024,
             late_ff=None, window=0.134, sp_end=None, pressure=12.0, k1_fixed=False):
    """late_ff: list of (t_ms, counts) appended after the release, e.g. a late negative push."""
    t_cd = T0 * 1e3
    ff = "0,0"
    if bias:
        ff = f"0,0;{ramp[0]:g},0;{ramp[1]:g},{bias};{T0 - 0.3:g},{bias};{T0 + release:g},0"
    if late_ff:
        ff += ";" + ";".join(f"{t:g},{v}" for t, v in late_ff)
    setpoint = shift_pwl(SP[sp], T0 - 1.2)
    if sp_end:
        setpoint += ";" + ";".join(f"{t:g},{v}" for t, v in sp_end)
    pid = PidConfig(setpoint=setpoint, feed_forward=ff, Kp=Kp, window_s=window, output_integrator=True,
                    k1_fixed=k1_fixed)
    return Scenario(U_bt=U_Bt, U_cd=U_cd, t_bt_us=t_cd - 200, t_cd_us=t_cd, pressure_mpa=pressure,
                    pid=pid, record_ms=T0 + 120)


def with_position(sc, scale=1.25):
    ref = run(sc, P, h=H, overrides={"c_shift": 0.0})
    r, v = suggest(ref, P)
    r = ";".join(f"{a.split(',')[0]},{min(16, round(float(a.split(',')[1]) * scale))}" for a in r.split(";"))
    return replace(sc, radial_waveform=r, vertical_waveform=v), ref


def report(name, sc, scale=1.25):
    sc2, ref = with_position(sc, scale)
    r = run(sc2, P, h=H)
    s = r.summary
    print(f"{name:44s} {r.duration_ms:6.1f} ms [{r.end_reason[:18]:18s}] flux-only {ref.duration_ms:6.1f} | "
          f"phi {s.get('phi_start_Vs')}->{s.get('phi_end_Vs')} used {s.get('flux_used_Vs')} | Ip {s.get('Ip_max_kA')} "
          f"q {s.get('q_min')} U {s.get('U_loop_mean_V')} Uc_end {s.get('Uc_end_V')} Ia {s.get('Ia_max_A')} "
          f"Vaux {s.get('Vaux_max_V')} K1 {s.get('k1_overflow')}")
    return r, ref, sc2


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "depth"
    if what == "depth":
        for b in (0, 3000, 5000, 7000, 8000):
            report(f"900/320 SP50 bias {b}", scenario(bias=b))
    elif what == "timing":
        for T0, ramp in ((15, (2, 10)), (25, (3, 18)), (35, (3, 25)), (45, (3, 30))):
            report(f"T0 {T0} ramp {ramp}", scenario(T0=T0, ramp=ramp))
        for rel in (1, 4, 10, 20):
            report(f"release over {rel} ms", scenario(release=rel))
    elif what == "banks":
        for U_Bt in (775, 900, 1100):
            for U_cd in (240, 260, 280, 300, 320, 360):
                report(f"bias 8000 {U_Bt}/{U_cd}", scenario(U_Bt=U_Bt, U_cd=U_cd))
    elif what == "lowip":
        for U_Bt in (900, 1100, 1200):
            for U_cd in (200, 220, 240):
                for sp in ("SP40", "SP30", "SP20"):
                    report(f"T0 45 bias {U_Bt}/{U_cd} {sp} Kp-2048", scenario(T0=45, ramp=(3, 30), U_Bt=U_Bt, U_cd=U_cd, sp=sp, Kp=-2048))
    elif what == "ffbrake":
        # pure feed-forward: bias, release at breakdown, then a braking plateau; PID off
        for lvl in (4000, 6000, 8000):
            for t_on in (8, 15):
                sc = scenario(T0=45, ramp=(3, 30), U_Bt=1100, U_cd=240, Kp=0,
                              late_ff=[(45 + t_on, 0), (45 + t_on + 5, lvl), (125, lvl), (130, 0)])
                report(f"FF brake {lvl} from +{t_on} ms, 1100/240", sc)
    elif what == "shift":
        # feed-forward moves flux from early to late: brake (+) after burn-through, drive (-) late
        for banks in ((1200, 200), (1100, 220), (900, 220)):
            U_Bt, U_cd = banks
            base = dict(T0=45, ramp=(3, 30), U_Bt=U_Bt, U_cd=U_cd)
            report(f"{U_Bt}/{U_cd} brake only (ref)", scenario(**base, Kp=0,
                   late_ff=[(53, 0), (58, 8000), (130, 8000), (133, 0)]))
            for tx in (70, 80, 90, 100):
                ff = [(53, 0), (58, 8000), (tx, 8000), (tx + 10, -8000), (130, -8000), (133, 0)]
                report(f"{U_Bt}/{U_cd} brake->drive at {tx}, FF only", scenario(**base, Kp=0, late_ff=ff))
                report(f"{U_Bt}/{U_cd} brake->drive at {tx}, + PID SP40 Kp-1024", scenario(**base, Kp=-1024, sp="SP40",
                       late_ff=ff, k1_fixed=True))
    elif what == "mc":
        from gm.montecarlo import run_many, stats
        BRAKE = lambda T0: [(T0 + 8, 0), (T0 + 13, 8000), (T0 + 85, 8000), (T0 + 88, 0)]
        cands = [
            ("C0 900/300 no bias, T0 1.2, PID SP50", scenario(T0=1.2, bias=0, U_cd=300)),
            ("C1 900/300 bias, T0 35, PID SP50", scenario(T0=35, ramp=(3, 25), U_cd=300)),
            ("C2 900/260 bias, T0 35, PID SP50", scenario(T0=35, ramp=(3, 25), U_cd=260)),
            ("C3 1100/260 bias, T0 45, PID SP40 Kp-2048", scenario(T0=45, ramp=(3, 30), U_Bt=1100, U_cd=260, sp="SP40", Kp=-2048)),
            ("C4 1100/240 bias, T0 45, FF brake", scenario(T0=45, ramp=(3, 30), U_Bt=1100, U_cd=240, Kp=0, late_ff=BRAKE(45))),
            ("C5 1200/220 bias, T0 45, FF brake", scenario(T0=45, ramp=(3, 30), U_Bt=1200, U_cd=220, Kp=0, late_ff=BRAKE(45))),
        ]
        out = []
        for name, sc in cands:
            sc2, ref = with_position(sc)
            nom = run(sc2, P, h=H)
            st = stats(run_many(sc2, 40, P, seed=5, h=H))
            fails = st["end_reasons"].get("radiative collapse (burn-through failed)", 0) + st["end_reasons"].get("no breakdown", 0)
            print(f"{name:44s} nominal {nom.duration_ms:6.1f} | MC median {st['duration_median_ms']} p10 {st['duration_p10_ms']} "
                  f"p90 {st['duration_p90_ms']} max {st['duration_max_ms']} | failed start {fails}/40 | {st['end_reasons']}")
            out.append({"name": name, "nominal": nom.summary, "mc": st, "flux_only": ref.duration_ms,
                        "radial": sc2.radial_waveform, "vertical": sc2.vertical_waveform,
                        "ff": sc2.pid.feed_forward, "setpoint": sc2.pid.setpoint, "Kp": sc2.pid.Kp,
                        "U_Bt": sc2.U_bt, "U_cd": sc2.U_cd, "t_bt_us": sc2.t_bt_us, "t_cd_us": sc2.t_cd_us})
        json.dump(out, open("results/bias_candidates.json", "w"), indent=1, default=float)
    elif what == "setpoint":
        for sp in ("SP40", "SP50", "SP60"):
            for Kp in (-512, -1024, -2048):
                report(f"bias 8000 900/320 {sp} Kp {Kp}", scenario(sp=sp, Kp=Kp))
