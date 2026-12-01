"""Clean-current study: a linear ramp-up, a flat top and a linear ramp-down, Bt/Ecd at the usual 1.0/1.2 ms.

    python build_flattop.py            # uses results/flattop_grid.json and results/flattop_designs.json
    python build_flattop.py --grid     # also re-runs the target grid, both walls (about 5 min on 8 cores)
    python build_flattop.py --design   # also re-fits the feed-forward of the lines (about 2 min)
    python build_flattop.py --ki       # also re-runs the Ki comparison (about 2 min)
    python build_flattop.py --whatif   # also re-runs the hardware/firmware what-ifs (finer Ki, a second AE Techron)
    python build_flattop.py --range    # also re-runs "is there more in the coil?" (about 60 fits, 8 min on 8 cores)

Bitstream 1.3.0 only (130 ms window, K1 fixed). Since the model's round 3 a Session's wall state sets the natural
plateau (gm/params.default_params(wall=...)): the T-lines are designed for a median wall (what an unknown day starts
from), T2r for the reference Session 4812 (the repeat set #55105-#55118). T6 (recommended) is T2 raised to 6.6 kA with
the ramp ending at 23 ms and a robust feed-forward; T2 is its 6.3 kA fallback.

Writes results/flattop.json and report/flattop-data.json (the page golem-flat-top.html reads it).
Nothing here is fired: every command line is text for the operator.
"""
import json
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from gm.commandline import parse
from gm.fpga import parse_pwl, pwl_value
from gm.montecarlo import run_many
from gm.params import default_params
from gm.shots import load
from gm.simulate import run
from gm.trapezoid import (A_PER_COUNT, command, fit_feed_forward, fit_trapezoid, metrics, pid_group, pos_group,
                          setpoint_string, target_at)
from gm.waveforms import suggest
from run_proposal import CS55094, POS, line

ROOT = Path(__file__).parent
RES, OUT = ROOT / "results", ROOT / "report"
WALLS = {"median": default_params(wall="median"), "reference": default_params(wall="reference")}
P = WALLS["median"]
H = 25e-6
REC = 80.0
DAC_FS = 2.2
K130 = [0, 3.6, 6, 9, 13, 17, 21, 25, 30, 35, 40, 44, 48, 52, 56, 64]   # the target grid
# The lines' breakpoints. 4.6 ms carries a short drive pulse (-3000 counts, about -55 A, back to 0 at
# 6 ms) right after breakdown: it lifts the loop voltage during burn-through. With the round-3 model it cuts
# burn-through failures from about 13 % to 9 % of the Monte Carlo copies (120 each, both walls); braking
# there raises them to about 15 %. (With the model before round 3 the gain looked larger: 15/80 -> 0/80.)
# 2026-12-02 (README "0D joint refit and the within-Session spread"; 480 copies per wall, gains 0, no position): on the
# joint3b constants the pulse no longer helped (10.0 % against 9.4 % without, braking 17.5 %); on the spread-objective
# constants every failure is the coil-independent ramp-up hazard (hazard_startup): 17.0 % with, 17.5 % without, 14.6 %
# braking (braking only delays Ip past 1 kA, which shortens the hazard window). The pulse is kept; the model gives it
# no burn-through benefit any more.
AID = -3000
KL130 = [0, 3.6, 4.6, 6, 8, 11, 15, 19, 23, 28, 33, 38, 43, 48, 54, 64]   # 16 breakpoints to 64 ms (T2r)
KLM = [0, 3.6, 4.6, 6, 8, 11, 14, 17, 21, 25, 29, 33, 37, 41, 46, 56]     # denser, to 56 ms (median-wall lines)
PIN = {2: AID, 3: 0.0, 4: 0.0, 15: 0.0}   # pulse; nothing at 6 and 8 ms (a brake there, which the fit picks to
                                          # straighten the ramp, fails burn-through with a stronger coupling); last 0
AID_FF = f"0,0;3.6,0;4.6,{AID};6,0"

# ---- the lines (feed-forward fitted by --design; see gm/trapezoid.fit_feed_forward) ----------------
# Priority (user, 2026-12-01): the straightest flat top. The fit weighs the flat top W_FLAT times the ramps, and every
# design is scored on how straight its flat top stays when the plasma differs from the design (STRAIGHT_DAY: changes of
# the size seen from shot to shot; STRAIGHT_BIG: twice that). The level sits about 10 % below the wall's natural
# plateau, so that the coil holds it by braking: driving spends the core flux the shot runs on. The flat top ends
# about 4 ms before the natural plateau starts to fall: the later it ends, the more a weaker shot sags (grid).
DESIGNS = {
    # key: (target (I [A], t0, tr, tf, te) [ms], knots, bitstream, Kp, FF bound [counts], pinned knots, Ki, wall)
    "T2": ((6300, 3.6, 22, 32, 46), KLM, "1.3.0", -4096, 7200, PIN, 0, "median"),
    "T3": ((6300, 3.6, 22, 32, 46), KLM, "1.3.0", 0, 7200, PIN, 0, "median"),
    "T5": ((6300, 3.6, 22, 32, 46), KLM, "1.3.0", -4096, 7200, PIN, -1, "median"),
    "T2r": ((8500, 3.6, 26, 40, 54), KL130, "1.3.0", -4096, 7200, PIN, 0, "reference"),
    # T6 (2026-12-01, "is there more in the coil?"): T2's margin spent on height. The ramp ends 1 ms later and the
    # feed-forward is fitted also on four changed plasmas (RANGE_TRAIN, robust); see the --range study below.
    "T6": ((6600, 3.6, 23, 32, 46), KLM, "1.3.0", -4096, 7200, PIN, 0, "median"),
}
ROBUST = {"T6"}    # designs whose feed-forward is fitted robustly, starting from T2's
GRID = {  # wall: (levels [A], ramp ends, flat-top ends, ramp-down lengths [ms]) around each wall's natural plateau
    "median": ([6000, 6300, 6600, 7000], [22], [30, 32, 34, 36], [14]),
    "reference": ([8000, 8500, 9000], [26], [38, 40, 42, 44], [14]),
}
W_FLAT = 25.0      # weight of the flat top against the ramps in the fit
STRAIGHT_DAY = [("confinement −10 %", "C_tau", 0.9), ("confinement +10 %", "C_tau", 1.1),
                ("impurities ×0.8", "f_imp", 0.8), ("impurities ×1.25", "f_imp", 1.25)]
STRAIGHT_BIG = [("confinement −20 %", "C_tau", 0.8), ("confinement +20 %", "C_tau", 1.2),
                ("impurities ×0.7", "f_imp", 0.7), ("impurities ×1.4", "f_imp", 1.4)]
SKEEP = ("rms_pct", "flat_pp_pct", "flat_dev_pct", "flat_tilt_pct", "flat_rms_pct", "flat_mean_kA", "up_lin_rms_pct",
         "down_lin_rms_pct", "t_below10_ms", "Ip_at_end_kA", "Ia_max_A", "dac_saturated_ms", "q_min")
WHAT = {
    "N0": "Reference for the day: T2's position waveforms, PID loaded with gains 0, feed-forward only the burn-through pulse (median wall)",
    "R0": "#55094's recipe as the model sees it: #55094's position waveforms + open-loop waveform, no PID (Session 4812's wall)",
    "T2": "Median wall: 6.3 kA trapezoid, fitted feed-forward, PID Kp −4096 (T6's fallback for a lower plateau)",
    "T3": "Median wall: the T2 trapezoid on feed-forward alone, gains 0",
    "T4": "Median wall: the T2 trapezoid on the PID alone, Kp −4096; feed-forward only the burn-through pulse",
    "T5": "Median wall: as T2 with Ki −1, feed-forward refitted with Ki in the loop",
    "T2r": "Session 4812's wall (the repeat set): 8.5 kA trapezoid, fitted feed-forward, PID Kp −4096",
    "T6": "Median wall: 6.6 kA trapezoid ramped to 23 ms, feed-forward fitted also on four changed plasmas, PID Kp −4096 (recommended)",
}


def sim(cmd, record_ms=REC, overrides=None, pid_extra=None, h=H, wall="median"):
    sc = replace(parse(cmd, **(pid_extra or {})), record_ms=record_ms)
    return sc, run(sc, WALLS[wall], h=h, overrides=overrides)


def straightness(cmd, tgt, Pw, pid_extra=None, traces_for=()):
    """How straight the flat top stays when the plasma differs from the design (position held): per change, a summary
    (mean and worst peak-to-peak of the day-sized and the large changes), and Ip/Ia traces for the changes named."""
    per, tr = {}, {}
    for grp, V in (("day", STRAIGHT_DAY), ("big", STRAIGHT_BIG)):
        for name, par, f in V:
            sc = replace(parse(cmd, **(pid_extra or {})), record_ms=REC)
            r = run(sc, Pw, h=H, overrides={par: getattr(Pw.plasma, par) * f, "c_shift": 0.0})
            m = metrics(r, tgt)
            per[name] = {"group": grp, **{k: m.get(k) for k in SKEEP}}
            if name in traces_for:
                tr[name] = {"Ip": down(r.t, r.traces["Ip"] / 1e3)[1], "Ia": down(r.t, r.traces["Ia"])[1]}
    s = {}
    for grp in ("day", "big"):
        pp = [v["flat_pp_pct"] for v in per.values() if v["group"] == grp and v.get("flat_pp_pct") is not None]
        s[f"{grp}_pp_mean"] = round(float(np.mean(pp)), 2) if pp else None
        s[f"{grp}_pp_max"] = round(float(np.max(pp)), 2) if pp else None
    return per, s, tr


def grid_job(a):
    wall, I, tr, tf, dn = a
    tgt = (I, 3.6, tr, tf, tf + dn)
    knots = KLM if wall == "median" else KL130
    o = fit_feed_forward(tgt, knots, version="1.3.0", kp=-4096, limit=7200, overrides={"c_shift": 0}, record_ms=REC,
                         w_flat=W_FLAT, max_nfev=60, pinned=PIN, P=WALLS[wall], ich=ich(wall))
    _, s, _ = straightness(o["command"], tgt, WALLS[wall])
    return {"wall": wall, "I": I, "tr": tr, "tf": tf, "te": tf + dn, "ff": o["ff"], **o["metrics"], **s}


def chamber_current(wall):
    """I_ch(t) of the natural shot (gains 0, the burn-through pulse) on this wall, for the setpoint."""
    _, r = sim(command(parts=[pid_group("0,0;64,0", 0, 0, ff=AID_FF, version="1.3.0")]), overrides={"c_shift": 0.0}, wall=wall)
    k = slice(None, None, 20)
    return (r.t[k] * 1e3).tolist(), r.traces["Ich"][k].tolist()


ICH = {}


def ich(wall):
    if wall not in ICH:
        ICH[wall] = chamber_current(wall)
    return ICH[wall]


def design_job(key, pool=None, ff0=None):
    tgt, knots, ver, kp, lim, pin, ki, wall = DESIGNS[key]
    rob = key in ROBUST
    o = fit_feed_forward(tgt, knots, version=ver, kp=kp, ki=ki, limit=lim, overrides={"c_shift": 0}, record_ms=REC,
                         w_flat=W_FLAT, max_nfev=60, pinned=pin, pool=pool, P=WALLS[wall], ich=ich(wall),
                         robust=train(WALLS[wall]) if rob else None, x0=ff_x0(ff0, knots, pin, lim) if ff0 else None)
    return key, {"target": tgt, "version": ver, "Kp": kp, "Ki": ki, "wall": wall, "setpoint": o["setpoint"],
                 "ff": o["ff"], "metrics": o["metrics"], "robust": rob}


# ---- what-ifs: a finer Ki step in the bitstream, a second AE Techron (300 A at DAC full scale) ---------------
# Each variant gets its own feed-forward fit, then the nominal run and the straightness test (position held). The
# second amplifier is modelled as twice the current per volt of DAC A into the same winding (300 A at 2.2 V), each
# amplifier keeping its 300 V compliance; its burn-through pulse is halved in counts so it stays at -55 A.
T2T, T2RT = DESIGNS["T2"][0], DESIGNS["T2r"][0]
WHATIF = [  # key, group, label, wall, target, Kp, Ki, ki_scale, gain factor
    ("A0", "ki", "Ki 0 (T2)", "median", T2T, -4096, 0, 1.0, 1),
    ("A1", "ki", "Ki −1/64", "median", T2T, -4096, -1, 1 / 64, 1),
    ("A2", "ki", "Ki −1/16", "median", T2T, -4096, -1, 1 / 16, 1),
    ("A3", "ki", "Ki −1/4", "median", T2T, -4096, -1, 1 / 4, 1),
    ("A4", "ki", "Ki −1 (T5, today's smallest step)", "median", T2T, -4096, -1, 1.0, 1),
    ("B0", "amp", "300 A, Kp −4096", "median", T2T, -4096, 0, 1.0, 2),
    ("B1", "amp", "300 A, Kp −4096, Ki −1", "median", T2T, -4096, -1, 1.0, 2),
    ("B2", "amp", "300 A, Kp −4096, Ki −1/4", "median", T2T, -4096, -1, 1 / 4, 2),
    ("B3", "amp", "300 A, Kp −4096, Ki −1, Session 4812", "reference", T2RT, -4096, -1, 1.0, 2),
    ("B4", "amp", "300 A, Kp −4096, Session 4812", "reference", T2RT, -4096, 0, 1.0, 2),
]


def whatif_job(spec):
    key, group, label, wall, tgt, kp, ki, kis, g = spec
    Pw = WALLS[wall].updated(amp_gain_A_per_V=WALLS[wall].machine.amp_gain_A_per_V * g)
    knots = KLM if wall == "median" else KL130
    pe = {"ki_scale": kis} if kis != 1.0 else None
    o = fit_feed_forward(tgt, knots, version="1.3.0", kp=kp, ki=ki, limit=7200, overrides={"c_shift": 0}, record_ms=REC,
                         w_flat=W_FLAT, max_nfev=60, pinned={**PIN, 2: AID / g}, P=Pw, ich=ich(wall), pid_extra=pe)
    r = o["result"]
    per, s, tr = straightness(o["command"], tgt, Pw, pe, traces_for=("confinement −10 %",))
    trace = traces(replace(parse(o["command"], **(pe or {})), record_ms=REC), r, tgt)
    trace["Ip_conf_m10"], trace["Ia_conf_m10"] = tr["confinement −10 %"]["Ip"], tr["confinement −10 %"]["Ia"]
    return {"key": key, "group": group, "label": label, "wall": wall, "target": tgt, "Kp": kp, "Ki": ki, "ki_scale": kis,
            "gain_factor": g, "ff": o["ff"], "setpoint": o["setpoint"], "nominal": {k: o["metrics"].get(k) for k in SKEEP},
            "straight": s, "per": per, "trace": trace}


# ---- does Ki help? the feed-forward refitted with each gain set, then the straightness test ---------------------
KI_VARIANTS = [  # name, Kp, Ki, fitted feed-forward (else only the burn-through pulse)
    ("FF, Kp −4096 (T2)", -4096, 0, True), ("FF, Kp −4096, Ki −1 (T5)", -4096, -1, True),
    ("FF, Kp −4096, Ki −2", -4096, -2, True), ("FF, Kp −2048, Ki −1", -2048, -1, True),
    ("FF, Kp −8191", -8191, 0, True), ("FF, gains 0 (T3)", 0, 0, True),
    ("PID only, Kp −4096 (T4)", -4096, 0, False), ("PID only, Kp −8191", -8191, 0, False),
    ("PID only, Kp −4096, Ki −1", -4096, -1, False), ("PID only, Kp −8191, Ki −1", -8191, -1, False),
]


def ki_job(a):
    (name, kp, ki, fit), posw = a
    tgt, knots = DESIGNS["T2"][0], DESIGNS["T2"][1]
    sp = setpoint_string(tgt, knots[-1], ich("median"))
    if fit:
        o = fit_feed_forward(tgt, knots, version="1.3.0", kp=kp, ki=ki, limit=7200, overrides={"c_shift": 0},
                             record_ms=REC, w_flat=W_FLAT, max_nfev=60, pinned=PIN, pos=posw, P=P, ich=ich("median"))
        cmd, ff = o["command"], o["ff"]
    else:
        ff = AID_FF
        cmd = command(parts=[pos_group(*posw), pid_group(sp, kp, ki, ff=ff, version="1.3.0")])
    _, r = sim(cmd, overrides={"c_shift": 0.0})
    nm = metrics(r, tgt)
    per, s, _ = straightness(cmd, tgt, P)
    return {"name": name, "Kp": kp, "Ki": ki, "fitted_ff": fit, "ff": ff, "command": cmd,
            "nominal": {k: nm.get(k) for k in SKEEP}, "straight": s, "per": per}


# ---- is there coil range left in T2? (user, 2026-12-01: "the full range is not used until the ramp down") -------------
# In T2's nominal run the coil reaches +150 A only in the ramp down. coil_use() shows where the changed plasmas put it;
# range_job() then spends the margin on purpose: a feed-forward fitted also on changed plasmas (robust, see
# gm/trapezoid.fit_feed_forward), the feed-forward up to full scale, Kp −8191, and wider or higher targets. The robust
# fit's plasmas are kept apart from the scoring sets STRAIGHT_DAY/BIG: two combined changes and two single ones, each
# smaller than a day's (factors on the wall's C_tau and f_imp). Every fit starts from T2's feed-forward.
RANGE_TRAIN = [{"C_tau": 0.92, "f_imp": 1.15}, {"C_tau": 1.08, "f_imp": 0.87}, {"C_tau": 0.93}, {"f_imp": 0.85}]
RANGE_T2 = [  # key, label, Kp, FF bound [counts], robust: other ways to spend T2's margin on T2's target
    ("R2", "fitted also on four changed plasmas", -4096, 7200, True),
    ("R3", "as R2, feed-forward up to full scale", -4096, 8191, True),
    ("R4", "as R2, Kp −8191", -8191, 7200, True),
]
RANGE_GRID = ([6300, 6600, 7000], [20, 22], [32, 34, 36])      # levels [A], ramp ends, flat-top ends [ms]; down 14 ms
RANGE_FINE = ([6600, 6800, 7000], [22, 23, 24], [32, 33])      # robust fits only, the higher levels


def train(Pw):
    return [{k: getattr(Pw.plasma, k) * f for k, f in v.items()} for v in RANGE_TRAIN]


def ff_x0(ff, knots, pinned, lim):
    pts = dict((float(a), float(b)) for a, b in (p.split(",") for p in ff.split(";")))
    fixed = {j for j, k in enumerate(knots) if k <= 3.6} | set(pinned)
    return np.clip([pts.get(float(k), 0.0) / 1000 for j, k in enumerate(knots) if j not in fixed], -lim / 1000, lim / 1000)


def coil_use(cmd, tgt, Pw=P):
    """Nominal and each straightness change (position held): when the coil first reaches +/-148 A, where it is at the
    flat top's start and end, and Ip/Ia traces (nominal and the day-sized changes)."""
    out = {}
    for name, par, f in [("nominal", None, 1.0), *STRAIGHT_DAY, *STRAIGHT_BIG]:
        ov = {"c_shift": 0.0, **({par: getattr(Pw.plasma, par) * f} if par else {})}
        sc = replace(parse(cmd), record_ms=REC)
        r = run(sc, Pw, h=H, overrides=ov)
        t, ia = r.t * 1e3, r.traces["Ia"]
        hit = lambda k: round(float(t[np.argmax(k)]), 1) if np.any(k) else None
        row = {"group": "nominal" if par is None else ("day" if (name, par, f) in STRAIGHT_DAY else "big"),
               "t_rail_hi": hit(ia > 148), "t_rail_lo": hit(ia < -148),
               "Ia_tr": round(float(np.interp(tgt[2], t, ia))), "Ia_tf": round(float(np.interp(tgt[3], t, ia))),
               "flat_pp_pct": metrics(r, tgt).get("flat_pp_pct")}
        if row["group"] != "big":
            row["Ip"], row["Ia"] = down(r.t, r.traces["Ip"] / 1e3)[1], down(r.t, ia)[1]
        out[name] = row
    return out


def range_job(a):
    """One target and one fit: (I, tr, tf, robust, Kp, FF bound, start FF, keep traces)."""
    I, tr, tf, rob, kp, lim, ff0, keep = a
    tgt = (I, 3.6, tr, tf, tf + 14)
    o = fit_feed_forward(tgt, KLM, version="1.3.0", kp=kp, limit=lim, overrides={"c_shift": 0}, record_ms=REC,
                         w_flat=W_FLAT, max_nfev=60, pinned=PIN, P=P, ich=ich("median"),
                         robust=train(P) if rob else None, x0=ff_x0(ff0, KLM, PIN, lim))
    per, s, _ = straightness(o["command"], tgt, P)
    out = {"target": tgt, "robust": rob, "Kp": kp, "limit": lim, "ff": o["ff"], "setpoint": o["setpoint"],
           "command": o["command"], "nominal": {k: o["metrics"].get(k) for k in SKEEP}, "straight": s, "per": per}
    if keep:
        out["use"] = coil_use(o["command"], tgt)
        out["trace"] = traces(replace(parse(o["command"]), record_ms=REC), o["result"], tgt)
    return out


def down(t, y, dt=0.25e-3, tmax=REC * 1e-3):
    tt = np.arange(0, tmax, dt)
    v = np.interp(tt, t, y)
    return [round(float(x) * 1e3, 2) for x in tt], [None if not np.isfinite(x) else round(float(x), 4) for x in v]


def with_position(core_cmd_parts, banks, scale_try=(1.25, 1.0, 1.5), tgt=None, wall="median"):
    """Shape position waveforms from the run without position effects, scale the radial one, keep the best."""
    base = command(parts=core_cmd_parts, **banks)
    _, ref = sim(base, overrides={"c_shift": 0.0}, wall=wall)
    r0, v = suggest(ref, WALLS[wall])
    best = None
    for s in scale_try:
        r = ";".join(f"{a.split(',')[0]},{min(16, round(float(a.split(',')[1]) * s))}" for a in r0.split(";"))
        cmd = command(parts=[pos_group(r, v), *core_cmd_parts], **banks)
        _, res = sim(cmd, wall=wall)
        lost = res.end_reason.startswith("position") and tgt and (res.t_end or 1) * 1e3 < tgt[4] - 2
        score = (100 if lost else 0) + (metrics(res, tgt).get("rms_pct", 99) if tgt else -res.duration_ms)
        if best is None or score < best[0]:
            best = (score, cmd, s, r, v)
    return best[1], best[2], best[3], best[4]


def traces(sc, r, tgt):
    o, t = r.traces, r.t
    out = {}
    tt, out["Ip"] = down(t, o["Ip"] / 1e3)
    out["t"] = tt
    out["target"] = None if tgt is None else [round(float(x) / 1e3, 4) for x in target_at(tgt, np.array(tt))]
    for k in ("U_loop", "Ia", "phi", "shift"):
        out[k] = down(t, o[k])[1]
    out["q"] = down(t, np.where(o["Ip"] > 500, o["q"], np.nan))[1]
    out["dac_counts"] = down(t, o["dac"] / DAC_FS * 8192)[1]
    win = sc.pid.window_s * 1e3 if sc.pid else 0
    sp = parse_pwl(sc.pid.setpoint) if sc.pid else None
    ff = parse_pwl(sc.pid.feed_forward) if sc.pid and sc.pid.feed_forward else None
    out["sp_counts"] = [None if not sp or x >= win else round(pwl_value(sp, x * 1e-3)) for x in tt]
    out["ff_counts"] = [None if not ff or x >= win else round(pwl_value(ff, x * 1e-3)) for x in tt]
    out["window_ms"] = win
    return out


def mc_job(args):
    key, cmd, tgt, n, seed, wall = args
    sc = replace(parse(cmd), record_ms=REC)
    runs = run_many(sc, n, WALLS[wall], seed=seed, h=H)
    tt = np.arange(0, REC * 1e-3, 0.25e-3)
    # the band and the statistics: copies that completed the flat top (started, no random disruption, still alive at
    # tf); how many did is reported separately
    whole = [r for r in runs if r.t_start is not None and (r.summary.get("Ip_max_kA") or 0) >= 1.0
             and not r.end_reason.startswith("MHD") and (r.t_end is None or r.t_end * 1e3 >= tgt[3])]
    M = np.array([np.interp(tt, r.t, r.traces["Ip"]) for r in whole]) / 1e3
    ok = [m for m in (metrics(r, tgt) for r in whole) if m.get("ok")]
    early = {}
    for r in runs:
        if r.t_start is not None and r.t_end is not None and r.t_end * 1e3 < tgt[3] and (r.summary.get("Ip_max_kA") or 0) >= 1.0:
            k = r.end_reason.split(" (")[0]
            early[k] = early.get(k, 0) + 1
    fails = sum(1 for r in runs if r.t_start is None or (r.summary.get("Ip_max_kA") or 0) < 1.0
                or (r.end_reason.startswith("radiative") and r.t_end * 1e3 < 12)
                or r.end_reason.startswith("fast quench in the ramp-up"))      # 0D since 2026-12-02 (hazard_startup)
    pick = lambda k: [m[k] for m in ok if m.get(k) is not None]
    sat = [r.summary.get("dac_saturated_ms") or 0 for r in whole]
    q = lambda xs, p: round(float(np.percentile(xs, p)), 2) if xs else None
    reasons = {}
    for r in runs:
        reasons[r.end_reason] = reasons.get(r.end_reason, 0) + 1
    return key, {
        "n": n, "n_band": len(whole), "completed_flat": round(len(whole) / n, 2), "ended_in_flat_top": early,
        "start_failures": fails, "k1_overflows": sum(1 for r in runs if r.summary.get("k1_overflow")),
        "t": [round(x * 1e3, 2) for x in tt],
        "p10": [round(float(x), 3) for x in np.percentile(M, 10, axis=0)],
        "p50": [round(float(x), 3) for x in np.percentile(M, 50, axis=0)],
        "p90": [round(float(x), 3) for x in np.percentile(M, 90, axis=0)],
        "rms_pct_median": q(pick("rms_pct"), 50), "rms_pct_p90": q(pick("rms_pct"), 90),
        "flat_pp_median": q(pick("flat_pp_pct"), 50), "flat_pp_p90": q(pick("flat_pp_pct"), 90),
        "flat_rms_median": q(pick("flat_rms_pct"), 50), "down_lin_median": q(pick("down_lin_rms_pct"), 50),
        "t10_median": q(pick("t_below10_ms"), 50), "dac_saturated_median_ms": q(sat, 50),
        "Ip_at_end_median": q(pick("Ip_at_end_kA"), 50),
        "flat_mean_p10": q(pick("flat_mean_kA"), 10), "flat_mean_p90": q(pick("flat_mean_kA"), 90),
        "end_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
    }


def main():
    args = set(sys.argv[1:])
    data = {"generated": "2026-12-01", "amps_per_count": A_PER_COUNT}

    # 1. the target grid: which trapezoids the coil can reach (feed-forward only, flux only)
    gfile = RES / "flattop_grid.json"
    if "--grid" in args or not gfile.exists():
        import itertools
        jobs = [(w, *x) for w, ax in GRID.items() for x in itertools.product(*ax)]
        with Pool(8) as p:
            grid = p.map(grid_job, jobs)
        gfile.write_text(json.dumps(grid, default=float))
    data["grid"] = json.loads(gfile.read_text())

    # 2. the lines' feed-forward
    dfile = RES / "flattop_designs.json"
    designs = {} if "--design" in args or not dfile.exists() else json.loads(dfile.read_text())
    if any(k not in designs for k in DESIGNS):  # --design refits all; otherwise only the designs not in the cache
        with Pool(8) as p:                    # one line at a time, its Jacobian columns in parallel
            for k in DESIGNS:                 # T2 first: the robust ones start from its feed-forward
                if k not in designs:
                    designs[k] = design_job(k, p, designs["T2"]["ff"] if k in ROBUST else None)[1]
        dfile.write_text(json.dumps(designs, indent=1, default=float))

    # 3. measured shapes and the model's natural ones
    data["measured"] = []
    for n in (55094, 55118, 55105, 55075):
        s = load(n)
        t, ip = s.signals["Ip"]
        f = fit_trapezoid(t * 1e3, ip, s.t_end * 1e3)
        tt, y = down(t, ip / 1e3, tmax=min(REC * 1e-3, t[-1]))
        data["measured"].append({"shot": n, "U_bt": s.U_bt, "U_cd": s.U_cd, "end_ms": round(s.t_end * 1e3, 2),
                                 "Ip_at_end_kA": round(float(np.interp(s.t_end - 1e-3, t, ip)) / 1e3, 2),
                                 "fit": f, "t": tt, "Ip": y})
        print("measured", n, {k: round(v, 2) for k, v in f.items()})

    # 3b. the natural shot on each wall (N0's request: gains 0, only the burn-through pulse)
    data["walls"] = {}

    # 4. what the coil can do: open-loop feed-forward ramps on the 775/320 V shot, position held (median wall)
    data["authority"] = []
    for name, ff in (("no coil current", ""), ("brake: 0 → +146 A over 4–30 ms", "0,0;4,0;30,8000"),
                     ("drive: 0 → −146 A over 4–20 ms", "0,0;4,0;20,-8000"),
                     ("late brake: 0 → +146 A over 40–50 ms", "0,0;40,0;50,8000")):
        cmd = command(parts=[pid_group("0,0;130,0", 0, 0, ff=ff, version="1.3.0")])
        sc, r = sim(cmd, overrides={"c_shift": 0.0}, wall="median")
        tt, ip = down(r.t, r.traces["Ip"] / 1e3)
        data["authority"].append({"name": name, "ff": ff, "t": tt, "Ip": ip, "Ia": down(r.t, r.traces["Ia"])[1],
                                  "phi_end": r.summary.get("phi_end_Vs")})

    # 5. the lines, with position waveforms shaped to their own Ip
    banks = {}
    lines = {}
    lines["R0"] = {"command": line(POS, CS55094), "target": None, "wall": "reference"}
    for key in ("T2", "T3", "T5", "T2r", "T6"):
        d = designs[key]
        tgt = tuple(d["target"])
        core = [pid_group(d["setpoint"], d["Kp"], d["Ki"], ff=d["ff"], version=d["version"])]
        cmd, scale, rad, ver = with_position(core, banks, tgt=tgt, wall=d["wall"])
        lines[key] = {"command": cmd, "target": tgt, "radial_scale": scale, "radial": rad, "vertical": ver, "wall": d["wall"],
                      "setpoint": d["setpoint"], "ff": d["ff"], "Kp": d["Kp"], "Ki": d["Ki"], "version": d["version"]}
    d = designs["T2"]
    core = [pid_group(d["setpoint"], -4096, 0, ff=AID_FF, version="1.3.0")]
    cmd, scale, rad, ver = with_position(core, banks, tgt=tuple(d["target"]))
    lines["T4"] = {"command": cmd, "target": tuple(d["target"]), "radial_scale": scale, "radial": rad, "vertical": ver,
                   "wall": "median", "setpoint": d["setpoint"], "ff": AID_FF, "Kp": -4096, "Ki": 0, "version": "1.3.0"}
    n0 = command(parts=[pos_group(lines["T2"]["radial"], lines["T2"]["vertical"]),
                        pid_group("0,0;64,0", 0, 0, ff=AID_FF, version="1.3.0")], **banks)
    lines["N0"] = {"command": n0, "target": None, "setpoint": "0,0;64,0", "ff": AID_FF, "Kp": 0, "Ki": 0,
                   "version": "1.3.0", "wall": "median"}
    for wall in WALLS:
        for key, cmd in (("N0", n0), ("R0", lines["R0"]["command"])):
            sc, r = sim(cmd, wall=wall)
            t = r.t * 1e3
            sm = np.convolve(r.traces["Ip"], np.ones(80) / 80, mode="same")
            i = int(np.argmax(sm))
            j = i + int(np.argmax(sm[i:] < 0.97 * sm[i]))
            data["walls"].setdefault(wall, {})[key] = {
                "plateau_kA": round(float(sm[i]) / 1e3, 2), "t_plateau_ms": round(float(t[i]), 1), "t_fall3_ms": round(float(t[j]), 1),
                "t_end_ms": round(float((r.t_end or r.t[-1]) * 1e3), 1), "end": r.end_reason, "q_min": r.summary.get("q_min"),
                "t": down(r.t, r.traces["Ip"])[0], "Ip": down(r.t, r.traces["Ip"] / 1e3)[1], "phi": down(r.t, r.traces["phi"])[1]}
            print("wall", wall, key, {k: v for k, v in data["walls"][wall][key].items() if k not in ("t", "Ip", "phi")})

    data["lines"] = []
    for key in ("N0", "R0", "T2", "T3", "T4", "T5", "T2r", "T6"):
        L = lines[key]
        wall = L["wall"]
        sc, r = sim(L["command"], wall=wall)
        tend = (r.t_end or r.t[-1]) * 1e3
        if L["target"] is None:
            f = fit_trapezoid(r.t * 1e3, r.traces["Ip"], tend)
            L["fit"], L["fit_target"] = f, (f["I"], f["t0"], f["tr"], f["tf"], f["te"])
        tgt = L["target"] or L["fit_target"]
        _, rf = sim(L["command"], overrides={"c_shift": 0.0}, wall=wall)
        m = metrics(r, tgt)
        # plateau and where it starts to fall (3 % below the 2 ms running maximum)
        tt = r.t * 1e3
        sm = np.convolve(r.traces["Ip"], np.ones(80) / 80, mode="same")
        i = int(np.argmax(sm))
        j = i + int(np.argmax(sm[i:] < 0.97 * sm[i]))
        row = {"key": key, "what": WHAT[key], **{k: v for k, v in L.items() if k != "fit_target"},
               "fit_target": L.get("fit_target"), "plateau_kA": round(float(sm[i]) / 1e3, 2), "t_fall3_ms": round(float(tt[j]), 1),
               "metrics": m, "flux_only": metrics(rf, tgt), "summary": r.summary, "trace": traces(sc, r, L["target"])}
        if L["target"] is None:
            row["trace"]["target"] = [round(float(x) / 1e3, 4) for x in target_at(tgt, np.array(row["trace"]["t"]))]
        if L["target"] is not None:
            per, st, _ = straightness(L["command"], tgt, WALLS[wall])
            row["straight"], row["straight_per"] = st, per
        data["lines"].append(row)
        print(key, "plateau", row["plateau_kA"], "falls 3 % at", row["t_fall3_ms"])
        print(key, round(r.duration_ms, 1), r.end_reason, {k: m.get(k) for k in ("rms_pct", "flat_pp_pct", "flat_rms_pct",
              "up_lin_rms_pct", "down_rate_kA_ms", "down_lin_rms_pct", "t_below10_ms", "Ia_max_A", "k1_overflow", "q_min")})

    # 6. shot to shot: 40 Monte Carlo copies of each line
    jobs = [(row["key"], row["command"], tuple(row["target"] or row["fit_target"]), 40, 41, row["wall"]) for row in data["lines"]]
    with Pool(len(jobs)) as p:
        mc = dict(p.map(mc_job, jobs))
    for row in data["lines"]:
        row["mc"] = mc[row["key"]]
        print("MC", row["key"], {k: v for k, v in row["mc"].items() if k not in ("t", "p10", "p50", "p90")})

    # 7. does Ki help? (cached in results/flattop_ki.json; --ki re-runs it)
    kfile = RES / "flattop_ki.json"
    if "--ki" in args or not kfile.exists():
        posw = (lines["T2"]["radial"], lines["T2"]["vertical"])
        with Pool(8) as p:
            kres = p.map(ki_job, [(v, posw) for v in KI_VARIANTS])
        kfile.write_text(json.dumps(kres, indent=1, default=float))
    data["ki"] = json.loads(kfile.read_text())
    for k in data["ki"]:
        print("Ki", k["name"], k["nominal"]["flat_pp_pct"], k["straight"])

    # 8. how much of it is model: the lines under other model constants (same command, same wall unless "other wall")
    VAR = [("nominal", {}, {}), *STRAIGHT_DAY, *STRAIGHT_BIG,
           ("coupling −8 turns", {"N_aux": -8.0}, {}), ("coupling −15 turns", {"N_aux": -15.0}, {}),
           ("quench flux −5 mV·s", "phi_quench", -0.005),
           ("quench flux +5 mV·s", "phi_quench", 0.005), ("coil gain 60 A/V", {"amp_gain_A_per_V": 60.0}, {}),
           ("Rogowski scale +10 %", {}, {"amps_per_count": A_PER_COUNT * 1.1}), ("bank −2 %", "bank", {}),
           ("the other Session's wall", "wall", {})]
    data["sensitivity"] = {"variants": [v[0] for v in VAR], "rows": []}
    for row in data["lines"]:
        if row["key"] not in ("R0", "T2", "T4", "T5", "T2r", "T6"):
            continue
        tgt = tuple(row["target"] or row["fit_target"])
        Pw = WALLS[row["wall"]]
        vals = []
        for name, ov, extra in VAR:
            sc = replace(parse(row["command"], **(extra if isinstance(extra, dict) else {})), record_ms=REC)
            if ov == "bank":
                r = run(replace(sc, bank_reach=sc.bank_reach * 0.98), Pw, h=H, overrides={"c_shift": 0.0})
            elif ov == "wall":
                r = run(sc, WALLS["reference" if row["wall"] == "median" else "median"], h=H, overrides={"c_shift": 0.0})
            elif isinstance(ov, str):
                base = getattr(Pw.plasma, ov)
                r = run(sc, Pw, h=H, overrides={ov: base + extra if ov == "phi_quench" else base * extra, "c_shift": 0.0})
            else:
                r = run(sc, Pw, h=H, overrides={**ov, "c_shift": 0.0})
            m = metrics(r, tgt)
            vals.append({"rms_pct": m.get("rms_pct"), "flat_pp_pct": m.get("flat_pp_pct"), "flat_dev_pct": m.get("flat_dev_pct"), "end": r.end_reason,
                         "down_rate_kA_ms": m.get("down_rate_kA_ms"), "Ia_max_A": m.get("Ia_max_A"),
                         "flat_mean_kA": m.get("flat_mean_kA"), "t_below10_ms": m.get("t_below10_ms"),
                         "Ip_at_end_kA": m.get("Ip_at_end_kA")})
        data["sensitivity"]["rows"].append({"key": row["key"], "values": vals})
        print("sens", row["key"], [v["flat_pp_pct"] for v in vals])

    # 10. the what-ifs (cached; --whatif re-runs them)
    wfile = RES / "flattop_whatif.json"
    if "--whatif" in args or not wfile.exists():
        with Pool(len(WHATIF)) as p:
            wfile.write_text(json.dumps(p.map(whatif_job, WHATIF), default=float))
    data["whatif"] = json.loads(wfile.read_text())
    for w in data["whatif"]:
        print("whatif", w["key"], w["label"], {k: w["nominal"].get(k) for k in ("flat_pp_pct", "flat_dev_pct", "rms_pct", "Ia_max_A", "Ip_at_end_kA")}, w["straight"])

    # 11. is there coil range left in T2? (cached; --range re-runs it)
    rfile = RES / "flattop_range.json"
    if "--range" in args or not rfile.exists():
        ff0 = designs["T2"]["ff"]
        jobs = [(6300, 22, 32, rob, kp, lim, ff0, False) for _, _, kp, lim, rob in RANGE_T2]
        jobs += [(I, tr, tf, rob, -4096, 7200, ff0, False) for rob in (False, True) for I in RANGE_GRID[0]
                 for tr in RANGE_GRID[1] for tf in RANGE_GRID[2]]
        jobs += [(I, tr, tf, True, -4096, 7200, ff0, False) for I in RANGE_FINE[0] for tr in RANGE_FINE[1]
                 for tf in RANGE_FINE[2]]
        jobs += [(6300, tr, tf, True, -4096, 7200, ff0, False) for tr in (23, 24) for tf in (32, 33)]
        jobs = list(dict.fromkeys(jobs))
        with Pool(8) as p:
            res = p.map(range_job, jobs)
        rng = {"train": RANGE_TRAIN, "options": [], "grid": [],
               "use": {k: coil_use(lines[k]["command"], tuple(lines[k]["target"])) for k in ("T2", "T6")}}
        for a, r in zip(jobs, res):
            if a[:6] in [(6300, 22, 32, rob, kp, lim) for _, _, kp, lim, rob in RANGE_T2]:
                key, label = next((k, lb) for k, lb, kp, lim, rob in RANGE_T2 if (rob, kp, lim) == a[3:6])
                rng["options"].append({"key": key, "label": label, **{k: v for k, v in r.items() if k != "command"}})
            if a[4:6] == (-4096, 7200):
                rng["grid"].append({k: v for k, v in r.items() if k not in ("command", "per")})
        rfile.write_text(json.dumps(rng, default=float))
    data["range"] = json.loads(rfile.read_text())
    for o in data["range"]["options"]:
        print("range", o["key"], o["label"], o["nominal"]["flat_pp_pct"], o["straight"])

    RES.joinpath("flattop.json").write_text(json.dumps(
        {"lines": [{k: v for k, v in L.items() if k != "trace"} for L in data["lines"]],
         "sensitivity": data["sensitivity"]}, indent=1, default=float))
    OUT.joinpath("flattop-data.json").write_text(json.dumps(data, separators=(",", ":"), default=float))
    print("wrote", OUT / "flattop-data.json", OUT.joinpath("flattop-data.json").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
