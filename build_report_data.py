"""Collect everything the report page shows into report/data.json.

    python build_report_data.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from calibrate import scenario_of, scope_record
from gm.commandline import parse
from gm.montecarlo import run_many, stats
from gm.params import FITTED, default_params
from gm.shots import load
from gm.simulate import run
from run_proposal import CS55094, POS, POSX, line, pid

OUT = Path(__file__).with_name("report")
H = 25e-6
POSL = ("--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',"
        "radial_waveform='1000,0;4000,0;15000,0;40000,16;70000,16;85000,0',vertical_switch='on',"
        "vertical_waveform='1000,0;8000,0;40000,-16;70000,-16;85000,0'\"")


def down(t, y, dt=0.25e-3, tmax=None):
    tmax = tmax or t[-1]
    tt = np.arange(0, tmax, dt)
    return [round(float(x) * 1e3, 3) for x in tt], [None if not np.isfinite(v) else round(float(v), 4)
                                                    for v in np.interp(tt, t, y)]


def trace_set(res, tmax=0.085):
    o = res.traces
    out = {}
    for key, scale in (("Ip", 1e-3), ("U_loop", 1), ("phi", 1), ("q", 1), ("Ia", 1), ("shift", 1)):
        y = o[key] * scale
        if key == "q":
            y = np.where(o["Ip"] > 500, y, np.nan)
        t, v = down(res.t, y, 0.25e-3, tmax)
        out[key] = v
    out["t"] = t
    return out


def main():
    OUT.mkdir(exist_ok=True)
    P = default_params()
    data = {"generated": "2026-11-29", "fitted": json.loads(FITTED.read_text())}

    # 1. proposal lines: nominal traces
    TR = [
        ("#55094 recipe (open-loop waveform)", line(POS, CS55094)),
        ("PID loaded, gains 0", line(POS, pid("SP60", 0))),
        ("PID SP60, Kp −1024", line(POS, pid("SP60", -1024))),
        ("PID SP60, Kp +2048 (wrong sign)", line(POS, pid("SP60", 2048))),
    ]
    data["traces"] = []
    for name, cmd in TR:
        r = run(replace(parse(cmd), record_ms=90), P, h=H)
        data["traces"].append({"name": name, "summary": r.summary, **trace_set(r)})

    # 2. what limits the length: with and without the position model
    LIM = [
        ("775/320 V, POS, no current control", line(POS)),
        ("775/320 V, POS + open-loop waveform (#55094 recipe)", line(POS, CS55094)),
        ("775/320 V, POS + PID SPq35, Kp −1024", line(POS, pid("SPq35", -1024, "1.2.0"))),
        ("775/320 V, POS + PID SP50, Kp −1024", line(POS, pid("SP50", -1024, "1.2.0"))),
        ("900/320 V, POS, no current control", line(POS, U_Bt=900)),
        ("900/320 V, POSx + PID SPq35, Kp −1024", line(POSX, pid("SPq35", -1024, "1.2.0"), U_Bt=900)),
        ("900/320 V, POSx + open-loop waveform", line(POSX, CS55094, U_Bt=900)),
        ("1000/320 V, POSx + PID SPq35, Kp −1024", line(POSX, pid("SPq35", -1024, "1.2.0"), U_Bt=1000)),
    ]
    data["limits"] = []
    for name, cmd in LIM:
        sc = replace(parse(cmd), record_ms=100)
        a, b = run(sc, P, h=H), run(sc, P, h=H, overrides={"c_shift": 0.0})
        data["limits"].append({"name": name, "with_position": a.duration_ms, "reason": a.end_reason,
                               "flux_only": b.duration_ms, "U_mean": b.summary["U_loop_mean_V"],
                               "phi_end": b.summary["phi_end_Vs"]})

    # 3. revised series, simulated. Position waveforms shaped by gm/waveforms.suggest from a
    #    run without position effects; "x1.25" scales the radial one (clipped at 16 V).
    from gm.waveforms import suggest

    def shaped(cmd_parts, U_Bt, scale):
        base = replace(parse(line(*cmd_parts, U_Bt=U_Bt)), record_ms=100)
        ref = run(base, P, h=H, overrides={"c_shift": 0.0})
        r, v = suggest(ref, P)
        r = ";".join(f"{a.split(',')[0]},{min(16, round(float(a.split(',')[1]) * scale))}" for a in r.split(";"))
        pos = (f"--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',"
               f"radial_waveform='{r}',vertical_switch='on',vertical_waveform='{v}'\"")
        return line(pos, *cmd_parts, U_Bt=U_Bt)

    REV = [
        ("R1", "775/320 V, #55094 position waveforms, PID loaded with gains 0, record 90 ms (new reference)",
         line(POS, pid("SP60", 0, "1.2.0"))),
        ("R2", "775/320 V, shaped position waveforms, PID SP50, Kp −1024",
         shaped([pid("SP50", -1024, "1.2.0")], 775, 1.0)),
        ("R3", "775/320 V, shaped position waveforms with radial x1.25, PID SP50, Kp −1024",
         shaped([pid("SP50", -1024, "1.2.0")], 775, 1.25)),
        ("R4", "850/320 V, shaped position waveforms with radial x1.25, PID SP50, Kp −1024",
         shaped([pid("SP50", -1024, "1.2.0")], 850, 1.25)),
        ("R5", "900/320 V, shaped position waveforms with radial x1.25, PID SPq35, Kp −1024",
         shaped([pid("SPq35", -1024, "1.2.0")], 900, 1.25)),
        ("R6", "900/320 V, shaped position waveforms with radial x1.25, #55094 open-loop waveform, no PID",
         shaped([CS55094], 900, 1.25)),
    ]
    data["revised"] = []
    for key, what, cmd in REV:
        sc = replace(parse(cmd), record_ms=100)
        a, b = run(sc, P, h=H), run(sc, P, h=H, overrides={"c_shift": 0.0})
        mc = stats(run_many(sc, 40, P, seed=11))
        data["revised"].append({"key": key, "what": what, "command": cmd, "nominal": a.summary,
                                "flux_only": b.duration_ms, "mc": mc,
                                "radial": sc.radial_waveform, "vertical": sc.vertical_waveform})
        print(key, round(a.duration_ms, 1), a.end_reason, round(b.duration_ms, 1), mc["duration_median_ms"])
        if key == "R5":
            data["traces"].append({"name": "900 V, shaped position (R5), PID SPq35, Kp −1024", "summary": a.summary,
                                   **trace_set(a)})

    # 4. Monte Carlo table of the original proposal
    data["proposal"] = json.loads((Path(__file__).with_name("results") / "proposal.json").read_text())

    # 5. validation: Ip and U_loop, measured and model
    data["validation"] = []
    for n in (55094, 55118, 55075, 55099, 55074, 54785):
        s = load(n)
        r = run(scenario_of(s, record_ms=72), P, h=H)
        tp, ip = s.signal("Ip")
        tu, u = s.signal("U_loop")
        tmax = min(0.072, tp[-1])
        t, ipm = down(tp, ip / 1e3, 0.25e-3, tmax)
        _, ipx = down(r.t, r.traces["Ip"] / 1e3, 0.25e-3, tmax)
        _, um = down(tu, np.clip(u, -2, 14), 0.25e-3, tmax)
        _, ux = down(r.t, np.clip(r.traces["U_loop"], -2, 14), 0.25e-3, tmax)
        data["validation"].append({"shot": n, "U_bt": s.U_bt, "U_cd": s.U_cd, "p": s.pressure_mpa,
                                   "measured_ms": s.duration_ms, "model_ms": r.duration_ms,
                                   "model_reason": r.end_reason, "t": t, "Ip_meas": ipm, "Ip_model": ipx,
                                   "U_meas": um, "U_model": ux})

    # 6. closed-loop PID shots: DAC A and AE Techron current
    data["pid"] = []
    for n in (54975, 54978, 54983, 54984):
        s = load(n)
        r = run(scenario_of(s, record_ms=40), P, h=H)
        t0, v, I = scope_record(n)
        t, dm = down(t0, v, 0.2e-3, 0.035)
        _, dx = down(r.t, r.traces["dac"], 0.2e-3, 0.035)
        _, im = down(t0, np.convolve(I, np.ones(400) / 400, mode="same"), 0.2e-3, 0.035)
        _, ix = down(r.t, r.traces["Ia"], 0.2e-3, 0.035)
        data["pid"].append({"shot": n, "setpoint": s.params["infrastructure.real_time_pid"].get("FPGA_waveform"),
                            "Ki": s.params["infrastructure.real_time_pid"].get("PID_Ki"),
                            "plasma_end_ms": round(s.t_end * 1e3, 1), "t": t, "dac_meas": dm, "dac_model": dx,
                            "Ia_meas": im, "Ia_model": ix})

    # 7. Phase 6 (pre-bias), from build_phase6.py, and the sensitivity run
    res = Path(__file__).with_name("results")
    data["phase6"] = json.loads((res / "phase6.json").read_text())
    data["sensitivity"] = json.loads((res / "bias_sensitivity.json").read_text())
    (OUT / "data.json").write_text(json.dumps(data, separators=(",", ":"), default=float))
    print("wrote", OUT / "data.json", (OUT / "data.json").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
