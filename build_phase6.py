"""Phase 6 of the proposal: pre-bias the core with the AE Techron, release it at breakdown, brake.

Writes results/phase6.json: for every line the Dirigent-style command, the nominal run and a
40-copy Monte Carlo. Bitstream '1.3.0' (dirigent branch pid-v1.3.0, built clean 2026-11-30, not
yet on the board): a 130 ms window (24-bit counter, no field widening) and K1 fixed (control +
feed-forward saturates). gm.commandline sets both from the version. Nothing here is fired.
"""
import json
from dataclasses import replace

import numpy as np

from gm.commandline import parse
from gm.montecarlo import run_many, stats
from gm.params import default_params
from gm.simulate import run
from gm.waveforms import suggest

P = default_params()
H = 25e-6
T0 = 35.0                       # Ecd trigger [ms]; Bt fires 0.2 ms earlier
VERSION = "1.3.0"
BIAS = f"0,0;3,0;25,8000;{T0 - 0.3:g},8000;{T0 + 4:g},0"
BRAKE = f";{T0 + 8:g},0;{T0 + 13:g},8000;{T0 + 85:g},8000;{T0 + 88:g},0"
SP_OFF = "0,0;130,0"
SP40 = ";".join(["0,0"] + [f"{t + T0 - 1.2:g},{v}" for t, v in ((4, 0), (6, 1500), (9, 3000), (12, 3400), (50, 3400))])


def gas(p=12):
    return f"--infrastructure.workinggas \"S_mode='p_wg',S_gas='H',p_H={p},U_v=0\""


def banks(U_Bt, U_cd):
    return (f"--infrastructure.bt_ecd \"U_Bt={U_Bt},t_Bt={int(T0 * 1000 - 200)},U_cd={U_cd},t_cd={int(T0 * 1000)},"
            f"O_Bt='CW',O_cd='CW'\"")


def pid(ff, setpoint=SP_OFF, kp=0):
    ff_part = f",waveform_FF='{ff}'" if ff else ""
    return (f"--infrastructure.currentstabilization \"main_switch='off',FPGA_waveform='{setpoint}'{ff_part},"
            f"PID_Kp={kp},PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='{VERSION}'\"")


def position(radial, vertical):
    return (f"--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',radial_waveform='{radial}',"
            f"vertical_switch='on',vertical_waveform='{vertical}'\"")


def scenario_of(U_Bt, U_cd, ff, setpoint=SP_OFF, kp=0):
    sc = parse("./Dirigent.sh --discharge " + " ".join([banks(U_Bt, U_cd), gas(), pid(ff, setpoint, kp)]))
    assert sc.pid.window_s == 0.130 and sc.pid.k1_fixed, "gm.commandline should set both for 1.3.0"
    return replace(sc, record_ms=T0 + 120)


def shaped_line(U_Bt, U_cd, ff, setpoint=SP_OFF, kp=0, scale=1.25):
    sc = scenario_of(U_Bt, U_cd, ff, setpoint, kp)
    ref = run(sc, P, h=H, overrides={"c_shift": 0.0})
    r, v = suggest(ref, P)
    r = ";".join(f"{a.split(',')[0]},{min(16, round(float(a.split(',')[1]) * scale))}" for a in r.split(";"))
    cmd = "./Dirigent.sh --discharge " + " ".join([banks(U_Bt, U_cd), gas(), position(r, v), pid(ff, setpoint, kp)])
    return cmd, replace(sc, radial_waveform=r, vertical_waveform=v), ref


LINES = [
    ("B1ref", "775/320 V, delayed timing, no bias (checks that the later trigger alone changes nothing)", 775, 320, "", SP_OFF, 0),
    ("B1", "775/320 V, bias 8000 counts released at breakdown, no braking", 775, 320, BIAS, SP_OFF, 0),
    ("B2", "775/320 V, bias + feed-forward brake (8000 counts from +13 ms)", 775, 320, BIAS + BRAKE, SP_OFF, 0),
    ("B3", "775/280 V, bias + brake (the bias release carries the breakdown)", 775, 280, BIAS + BRAKE, SP_OFF, 0),
    ("B4", "900/260 V, bias + brake", 900, 260, BIAS + BRAKE, SP_OFF, 0),
    ("B5", "1100/240 V, bias + brake", 1100, 240, BIAS + BRAKE, SP_OFF, 0),
    ("B6", "1200/220 V, bias + brake", 1200, 220, BIAS + BRAKE, SP_OFF, 0),
    ("B7", "1100/260 V, bias + PID SP40, Kp −2048 (needs the K1 fix)", 1100, 260, BIAS, SP40, -2048),
]


def trace(res, tmax):
    tt = np.arange(0, tmax, 0.25e-3)
    out = {"t": [round(x * 1e3, 2) for x in tt]}
    for k, s in (("Ip", 1e-3), ("U_loop", 1), ("phi", 1), ("Ia", 1), ("Uc", 1), ("shift", 1)):
        out[k] = [round(float(v), 4) for v in np.interp(tt, res.t, res.traces[k] * s)]
    return out


def main():
    out = {"T0_ms": T0, "version": VERSION, "bias_ff": BIAS, "brake_ff": BRAKE, "lines": []}
    for key, what, U_Bt, U_cd, ff, sp, kp in LINES:
        cmd, sc, ref = shaped_line(U_Bt, U_cd, ff, sp, kp)
        nom = run(sc, P, h=H)
        st = stats(run_many(sc, 40, P, seed=21, h=H))
        # start failures: no breakdown, burn-through collapse, and (0D since 2026-12-02) the ramp-up fast quench
        fails = sum(v for k, v in st["end_reasons"].items() if k.startswith(("radiative", "no breakdown", "fast quench in the ramp-up")))
        row = {"key": key, "what": what, "command": cmd, "nominal": nom.summary, "flux_only": ref.duration_ms,
               "mc": st, "start_failures": fails, "radial": sc.radial_waveform, "vertical": sc.vertical_waveform}
        if key in ("B1ref", "B1", "B2", "B5", "B6"):
            row["trace"] = trace(nom, (T0 + 100) * 1e-3)
        out["lines"].append(row)
        print(f"{key:5s} {nom.duration_ms:6.1f} ms ({nom.end_reason[:22]}) flux-only {ref.duration_ms:6.1f} | MC median "
              f"{st['duration_median_ms']} p90 {st['duration_p90_ms']} | start failures {fails}/40 | "
              f"phi {nom.summary.get('phi_start_Vs')}->{nom.summary.get('phi_end_Vs')} Ip {nom.summary.get('Ip_max_kA')} "
              f"q {nom.summary.get('q_min')} U {nom.summary.get('U_loop_mean_V')}")
    # vacuum test (B0): through Conductor, working_gas.vacuum=1
    vac = {}
    for name, ff in (("B0a", ""), ("B0b", BIAS)):
        sc = replace(scenario_of(800, 400, ff), pressure_mpa=0.0, record_ms=140)
        r = run(sc, P, h=H)
        i0 = np.searchsorted(r.t, T0 * 1e-3)
        vac[name] = {"phi_at_tcd": round(float(r.traces["phi"][i0]), 4), "phi_max": round(float(r.traces["phi"].max()), 4),
                     "swing": round(float(r.traces["phi"].max() - r.traces["phi"][i0]), 4),
                     "U_min_before": round(float(r.traces["U_loop"][:i0].min()), 2),
                     "Ich_min_before": round(float(r.traces["Ich"][:i0].min()), 0),
                     "Ia_at_tcd": round(float(r.traces["Ia"][i0]), 0), "trace": trace(r, 0.14)}
        print(name, {k: v for k, v in vac[name].items() if k != "trace"})
    out["vacuum"] = vac
    with open("results/phase6.json", "w") as f:
        json.dump(out, f, default=float)


def section_table(path="results/phase6.json", out="results/phase6_section_table.md"):
    """The predictions table of the proposal's Phase 6 section, from results/phase6.json (2026-12-02: the section in
    results/phase6_section.md was hand-copied and went stale twice). Paste it over the table in the proposal."""
    d = json.load(open(path))
    rows = ["| line | what | nominal [ms] | ends by | position held [ms] | MC median [ms] | start failures | "
            "core flux start → end [V·s] | Ip max [kA] | q min | mean U_loop [V] |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in d["lines"]:
        n, mc = r["nominal"], r["mc"]
        rows.append(f"| {r['key']} | {r['what']} | {n['duration_ms']:.1f} | {n['end_reason']} | {r['flux_only']:.1f} | "
                    f"{mc['duration_median_ms']} | {r['start_failures']}/40 | {n.get('phi_start_Vs', 0):+.3f} → "
                    f"{n.get('phi_end_Vs', 0):.3f} | {n.get('Ip_max_kA')} | {n.get('q_min')} | {n.get('U_loop_mean_V')} |")
    v = d["vacuum"]
    rows += ["", f"B0 (vacuum, 800/400 V): **B0a** without bias swings the core {v['B0a']['swing']:.3f} V·s. **B0b** with the "
             f"bias sits at {v['B0b']['phi_at_tcd']:+.3f} V·s when the bank fires and swings {v['B0b']['swing']:.3f} V·s; "
             f"before t_cd the loop voltage reaches {v['B0b']['U_min_before']:.1f} V and the chamber current "
             f"{v['B0b']['Ich_min_before']:.0f} A, with Bt off."]
    open(out, "w").write("\n".join(rows) + "\n")
    return out


if __name__ == "__main__":
    import sys
    if "--section" in sys.argv:
        print("wrote", section_table())
    else:
        main()
        print("wrote", section_table())
