"""Simulate the shot list of ../pid-long-discharge-proposal.md (and a few what-ifs).

    python run_proposal.py [--n 30] [--only NAME ...]

For every line: one nominal run (median wall, no random disruption) and n randomized
copies (wall state, bank voltage, random disruptions; see gm/montecarlo.py).
Writes results/proposal.json, results/proposal.md and results/traces_*.png.
"""
import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from gm.commandline import parse
from gm.montecarlo import run_many, stats
from gm.params import default_params
from gm.simulate import run

OUT = Path(__file__).with_name("results")

BASE = ("--infrastructure.bt_ecd \"U_Bt={U_Bt},t_Bt=1000,U_cd={U_cd},t_cd=1200,O_Bt='CW',O_cd='CW'\" "
        "--infrastructure.workinggas \"S_mode='p_wg',S_gas='H',p_H=12,U_v=0\"")
POS = ("--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',"
       "radial_waveform='1000,0;4000,0;15000,0;40000,16;50000,16;65000,0',vertical_switch='on',"
       "vertical_waveform='1000,0;8000,0;40000,-16;50000,-16;65000,0'\"")
POSX = ("--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',"
        "radial_waveform='1000,0;4000,0;15000,0;40000,16;55000,16;67000,10;85000,10;95000,0',vertical_switch='on',"
        "vertical_waveform='1000,0;8000,0;40000,-16;55000,-16;67000,-10;85000,-10;95000,0'\"")
CS55094 = ("--infrastructure.currentstabilization \"main_switch='on',"
           "waveform='1000,0;18000,0;20000,1;22000,3;24000,5;33000,14;55000,14;65000,0'\"")
SP = {
    "SP50": "0,0;4,0;6,1700;9,3800;12,4200;50,4200",
    "SP60": "0,0;4,0;6,1700;9,4200;12,5000;50,5000",
    "SP70": "0,0;4,0;6,1700;9,4600;12,5800;50,5800",
    "SP60d": "0,0;4,0;6,1700;9,4200;12,5000;30,5000;50,4200",
    "SP60x": "0,0;4,0;6,1700;9,4200;12,5000;67,5000",
    "SPq35": "0,0;4,0;6,1700;9,4200;12,5000;55,5000;67,3000",
    "SPq30": "0,0;4,0;6,1700;9,4200;12,5000;58,5000;67,3500",
    "SPq40": "0,0;4,0;6,1700;9,4200;12,5000;50,5000;67,2600",
}


def pid(sp, kp, version="1.1.1"):
    return (f"--infrastructure.currentstabilization \"main_switch='off',FPGA_waveform='{SP[sp]}',"
            f"PID_Kp={kp},PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='{version}'\"")


def line(*parts, U_Bt=775, U_cd=320):
    return "./Dirigent.sh --discharge " + " ".join([BASE.format(U_Bt=U_Bt, U_cd=U_cd), *parts])


def shot_list(kp_star):
    """(name, phase, command line, what it tests). kp_star: the stabilizing sign x 1024."""
    k = kp_star
    L = [
        ("REF-55094", "ref", line(POS, CS55094), "#55094's recipe: position + open-loop current stabilization"),
        ("REF-noCS", "ref", line(POS), "position only (what the PID lines start from)"),
        ("P0", "0", line(POS, pid("SP60", 0)), "PID loaded, gains 0"),
    ]
    for kp in (-256, 256):
        L.append((f"P1 Kp={kp:+d}", "1", line(POS, pid("SP60", kp)), "sign test"))
    for kp in (512, 1024, 2048):
        for s in (-1, 1):
            L.append((f"P2 Kp={s * kp:+d}", "2", line(POS, pid("SP60", s * kp)), "gain ladder"))
    for sp in ("SP50", "SP60", "SP70"):
        L.append((f"P3 {sp}", "3", line(POS, pid(sp, k)), f"flat-top level, Kp*={k}"))
    L.append(("P4 SP60d", "4", line(POS, pid("SP60d", k)), "late decline"))
    L.append(("P5a SP60 1.2.0", "5", line(POS, pid("SP60", k, "1.2.0")), "75 ms window, Phase-3 winner"))
    for sp in ("SP60x", "SPq30", "SPq35", "SPq40"):
        L.append((f"P5 {sp}", "5", line(POS, pid(sp, k, "1.2.0")), "75 ms window"))
    L.append(("P5d SPq35+POSx", "5", line(POSX, pid("SPq35", k, "1.2.0")), "scaled, extended position waveforms"))
    for U_Bt, U_cd in ((850, 320), (900, 320), (775, 300), (775, 340)):
        L.append((f"P5e {U_Bt}/{U_cd}", "5", line(POSX, pid("SPq35", k, "1.2.0"), U_Bt=U_Bt, U_cd=U_cd), "bank scan"))
    # what-ifs outside the proposal
    L.append(("W1 REF-55094+POSx", "what-if", line(POSX, CS55094), "#55094 recipe with extended position waveforms"))
    L.append(("W2 open-loop CS to 85 ms", "what-if",
              line(POSX, CS55094.replace("55000,14;65000,0", "55000,14;75000,14;85000,0")),
              "open-loop waveform held longer"))
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--record", type=float, default=100.0)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--gain-scale", type=float, default=1.0,
                    help="multiply the AE Techron gain for PID shots (what-if: more PID authority)")
    args = ap.parse_args()
    P = default_params()
    if args.gain_scale != 1.0:
        P = P.updated(amp_gain_A_per_V=P.machine.amp_gain_A_per_V * args.gain_scale)
    OUT.mkdir(exist_ok=True)
    # stabilizing sign: a positive Kp raises DAC A when Ip is below the setpoint, so the loop is stable
    # when d(U_loop)/d(DAC A) > 0, i.e. when gain x effective coupling x polarity > 0
    sign = 1 if P.machine.amp_gain_A_per_V * P.machine.N_aux > 0 else -1
    kp_star = sign * 1024
    rows = []
    tag = "" if args.gain_scale == 1.0 else f"_gain{args.gain_scale:g}"
    for name, phase, cmd, what in shot_list(kp_star):
        if args.only and not any(o in name for o in args.only):
            continue
        sc = replace(parse(cmd), record_ms=args.record, name=name)
        nominal = run(sc, P, h=25e-6)
        mc = stats(run_many(sc, args.n, P, seed=7)) if args.n else {}
        rows.append({"name": name, "phase": phase, "what": what, "command": cmd,
                     "nominal": nominal.summary, "mc": mc})
        print(f"{name:26s} nominal {nominal.summary['duration_ms']:5.1f} ms ({nominal.end_reason}); "
              f"MC median {mc.get('duration_median_ms')} p90 {mc.get('duration_p90_ms')} max {mc.get('duration_max_ms')}")
        np.savez_compressed(OUT / f"trace{tag}_{name.replace(' ', '_').replace('/', '-').replace('=', '')}.npz",
                            t=nominal.t, **nominal.traces)
    if args.n:
        (OUT / f"proposal{tag}.json").write_text(json.dumps({"kp_star": kp_star, "gain_scale": args.gain_scale,
                                                              "rows": rows}, indent=1, default=float))


if __name__ == "__main__":
    main()
