"""Held-out validation: every cached Conductor shot simulated from its own request and scored against its record.

    python validate.py [--mc N] [--wall session|unknown] [--model 0d|1d] [--out results/validation.json]
    --model 1d: the 1D plasma (gm/plasma1d.py) with gm/fitted_1d.json on top; default out results/validation_1d.json

Each shot is flagged "calibration" when any stage of calibrate.py that writes constants fits on it (tf, circuit, aux,
plasma, position, the repeat set of scatter/termination), else "held-out". Stage camera (only the vertical constants,
both ~0) and the report-only stages (density, runaway, breakdown) do not make a shot a calibration shot.

Per shot, from the nominal run (no randomness, median flux quench):
  ip_rms_kA     Ip misfit from the measured start to 1 ms before the measured end (model trace as it is, so a
                model that ends early or late pays for it)
  u_rms_V       U_loop misfit over the same window
  ip_max        model / measured
  dt_start_ms   model - measured plasma start
  dt_end_ms     model - measured end; "truncated" when the measured end is within 1.5 ms of the record end
                (then the measured end is a lower bound)
and from N Monte Carlo copies (gm/montecarlo.py, seed = shot number):
  fail_model    fraction of copies without a plasma of 5 ms
  pit           fraction of copies that end before the measured end (shots with a plasma >= 5 ms, not truncated):
                for a calibrated model of the scatter, uniform on 0..1 (mean 0.5, KS distance small)
Groups: held-out/calibration, U_cd, pressure, Session, stabilization.

The request does not always say what ran. From the discharge comments (data/conductor_index.json):
  "Techrons-OFF"  the stabilization amplifiers were switched off although the request has the waveforms on
                  (#55158-#55176): simulated as run, without stabilization
  probe          a probe in the chamber (calibrate.probe_shots: the EMTRAIC probe heads #55137-#55176 at r = 67-80 mm,
                  and the ball-pen probe #54814-#54822 at r = 70-100 mm; the limiter is at 85 mm):
                  the model has no probe; these shots are scored but kept out of the held-out and calibration groups
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from dataclasses import replace

import calibrate as C
from gm.montecarlo import run_many
from gm.shots import load
from gm.simulate import run

DATA = Path(__file__).with_name("data")
H = C.H
FAIL_MS = 5.0
U_BINS = (0, 300, 340, 390, 430, 470, 1e4)
P_BINS = (0, 9, 11, 13, 1e3)


def calibration_shots():
    tf = {55094, 55118, 54785, 55039, 54741, 55009, 55074, 54734}
    return (tf | set(C.CIRCUIT_SHOTS) | set(C.CIRCUIT_SCOPE_SHOTS) | set(C.AUX_SHOTS) | set(C.SCOPE_SHOTS)
            | set(C.PLASMA_SHOTS) | set(C.UNSTABILIZED) | set(C.HIGH_CURRENT) | {55094} | set(C.REPEATS))


def sessions():
    idx = json.loads((DATA / "conductor_index.json").read_text())
    return {e["shot"]: e.get("session_number") for e in idx}


def usable(s):
    p = s.params
    tef = p.get("infrastructure.toroidal_electric_field") or {}
    wg = p.get("infrastructure.working_gas") or {}
    trg = p.get("infrastructure.triggering") or {}
    return (s.meta.get("outcome") == "completed" and wg.get("gas") == "H2" and tef.get("connect_primary") == 1.0
            and (s.U_cd or 0) >= 150 and (s.U_bt or 0) >= 300 and (wg.get("pressure_mpa") or 0) >= 3
            and trg.get("ecd_delay_us") is not None and s.signal("Ip") is not None and s.signal("U_loop") is not None
            and s.meta.get("b_plasma") is not None)


def stab_kind(s):
    p = s.params
    if p.get("infrastructure.real_time_pid"):
        return "real_time_pid"
    pos = (p.get("infrastructure.position_stabilization") or {}).get("main_switch") == "on"
    cs = (p.get("infrastructure.current_stabilization") or {}).get("main_switch") == "on"
    return {(True, True): "position+current", (True, False): "position", (False, True): "current"}.get((pos, cs), "none")


def hardware_note(s):
    return "probe" if s.number in C.probe_shots() else None


def as_run(s, sc):
    return C.as_run(s, sc)


def score_shot(args):
    P, n, nmc, wall = args
    s = load(n)
    if wall == "session":                 # the shot's Session: wall inventory (stage density) and confinement (stage plasma)
        P = C.shot_params(P, n)
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t_rec = float(tp[-1])
    sc, override = as_run(s, C.scenario_of(s, record_ms=t_rec * 1e3))
    r = run(sc, P, h=H)
    meas_plasma = bool(s.meta.get("b_plasma")) and s.duration_ms > 0
    row = {"shot": n, "U_cd": s.U_cd, "U_bt": s.U_bt, "p_mpa": s.pressure_mpa, "stab": stab_kind(s),
           "meas_ms": round(s.duration_ms, 2), "model_ms": round(r.duration_ms, 2), "end_reason": r.end_reason,
           "ip_max_meas_kA": round(float(ip.max()) / 1e3, 2), "ip_max_model_kA": round(float(r.traces["Ip"].max()) / 1e3, 2),
           "note": hardware_note(s), "as_run": override, "model_outlasted": r.t_end is None and r.t_start is not None}
    if meas_plasma and s.t_start and s.t_end and s.duration_ms >= FAIL_MS:
        t0 = C.plasma_start(s)
        row["truncated"] = bool(s.t_end > t_rec - 1.5e-3)
        row["dt_end_ms"] = round(((r.t_end if r.t_end else r.t[-1]) - s.t_end) * 1e3, 2) if r.t_start else None
        row["dt_start_ms"] = round((r.t_start - t0) * 1e3, 2) if r.t_start else None
        k = (r.t >= t0) & (r.t <= s.t_end - 1e-3)
        if k.sum() > 10:
            e_ip = r.traces["Ip"][k] - np.interp(r.t[k], tp, ip)
            e_u = r.traces["U_loop"][k] - np.interp(r.t[k], tu, u)
            row["ip_rms_kA"] = round(float(np.sqrt(np.mean(e_ip ** 2))) / 1e3, 3)
            row["ip_bias_kA"] = round(float(np.mean(e_ip)) / 1e3, 3)
            row["u_rms_V"] = round(float(np.sqrt(np.mean(e_u ** 2))), 3)
            row["u_bias_V"] = round(float(np.mean(e_u)), 3)
    if nmc:
        runs = run_many(sc, nmc, P, seed=n, h=H, session_known=(wall == "session" and C.session_known(n)))
        d = np.array([x.duration_ms for x in runs])
        row["fail_model"] = round(float(np.mean(d < FAIL_MS)), 3)
        if meas_plasma and s.duration_ms >= FAIL_MS and not row.get("truncated"):
            ends = np.array([(x.t_end if x.t_end else x.t[-1]) for x in runs if x.duration_ms >= FAIL_MS])
            if len(ends):
                row["pit"] = round(float(np.mean(ends < s.t_end)), 3)
                row["mc_end_median_ms"] = round(float(np.median(ends)) * 1e3, 2)
    return row


def summarize(rows):
    """Medians and fractions of a group of rows."""
    def med(key, f=lambda v: v):
        v = [f(r[key]) for r in rows if r.get(key) is not None]
        return round(float(np.median(v)), 3) if v else None
    ends = [r for r in rows if r.get("dt_end_ms") is not None and not r.get("truncated")]
    pit = np.array([r["pit"] for r in rows if r.get("pit") is not None])
    fail_m = np.array([r["meas_ms"] < FAIL_MS for r in rows])
    out = {"n": len(rows), "n_with_plasma": int(np.sum(~fail_m)),
           "ip_rms_kA_median": med("ip_rms_kA"), "ip_bias_kA_median": med("ip_bias_kA"),
           "u_rms_V_median": med("u_rms_V"), "u_bias_V_median": med("u_bias_V"),
           "dt_start_ms_median": med("dt_start_ms"),
           "dt_end_ms_median": round(float(np.median([r["dt_end_ms"] for r in ends])), 2) if ends else None,
           "abs_dt_end_ms_median": round(float(np.median([abs(r["dt_end_ms"]) for r in ends])), 2) if ends else None,
           "fail_measured": round(float(np.mean(fail_m)), 3)}
    fm = [r["fail_model"] for r in rows if r.get("fail_model") is not None]
    if fm:
        out["fail_model"] = round(float(np.mean(fm)), 3)
        out["fail_binomial_se"] = round(float(np.sqrt(max(out["fail_measured"] * (1 - out["fail_measured"]), 1 / len(rows)) / len(rows))), 3)
    if len(pit):
        srt = np.sort(pit)
        ks = float(np.max(np.maximum(np.arange(1, len(srt) + 1) / len(srt) - srt, srt - np.arange(len(srt)) / len(srt))))
        out.update({"pit_n": int(len(pit)), "pit_mean": round(float(pit.mean()), 3), "pit_ks": round(ks, 3),
                    "pit_below_0.1": round(float(np.mean(pit < 0.1)), 3), "pit_above_0.9": round(float(np.mean(pit > 0.9)), 3)})
    return out


def groups(rows):
    clean = [r for r in rows if not r.get("note")]

    def binned(key, edges):
        out = {}
        for lo, hi in zip(edges, edges[1:]):
            g = [r for r in clean if r[key] is not None and lo <= r[key] < hi]
            if g:
                out[f"{lo:g}-{hi:g}"] = summarize(g)
        return out
    by_session = {}
    for r in rows:
        by_session.setdefault(str(r.get("session")), []).append(r)
    by_stab = {}
    for r in clean:
        by_stab.setdefault(r["stab"], []).append(r)
    return {"all": summarize(rows),
            "held_out": summarize([r for r in clean if not r["calibration"]]),
            "calibration": summarize([r for r in clean if r["calibration"]]),
            "probe_in_chamber": summarize([r for r in rows if r.get("note") == "probe"]),
            "U_cd": binned("U_cd", U_BINS), "pressure_mpa": binned("p_mpa", P_BINS),
            "session": {k: summarize(v) for k, v in sorted(by_session.items())},
            "stabilization": {k: summarize(v) for k, v in sorted(by_stab.items())}}


def validate(P=None, nmc=24, shots=None, pool=None, wall="session"):
    """wall: "session" uses what stages density and plasma fitted for the shot's Session (as when the Session is known:
    other shots of it are in those fits, so this is not held out at Session level), "unknown"
    the Sessions' median with the spread between Sessions in the Monte Carlo (as for a new Session)."""
    P = P or C.params()
    cal, ses = calibration_shots(), sessions()
    if shots is None:
        shots = []
        for f in sorted(DATA.glob("5*.npz")):
            try:
                s = load(int(f.stem))
            except Exception:
                continue
            if s.params and usable(s):
                shots.append(s.number)
    own = pool is None
    pool = pool or Pool(8)
    rows = pool.map(score_shot, [(P, n, nmc, wall) for n in shots], chunksize=1)
    if own:
        pool.close()
    for r in rows:
        r["calibration"] = r["shot"] in cal
        r["session"] = ses.get(r["shot"])
    return rows, groups(rows)


def print_table(g):
    cols = ("n", "ip_rms_kA_median", "ip_bias_kA_median", "u_rms_V_median", "dt_start_ms_median", "dt_end_ms_median",
            "abs_dt_end_ms_median", "fail_measured", "fail_model", "pit_mean", "pit_ks")
    print("%-26s" % "group" + "".join("%9s" % c.split("_")[0] + ("" if c == "n" else "") for c in cols))
    print("%-26s" % "" + "".join("%9s" % c.replace("_median", "")[-9:] for c in cols))

    def line(name, s):
        print("%-26s" % name[:26] + "".join("%9s" % ("-" if s.get(c) is None else s[c]) for c in cols))
    for k in ("all", "held_out", "calibration", "probe_in_chamber"):
        line(k, g[k])
    for key in ("U_cd", "pressure_mpa", "stabilization", "session"):
        for k, s in g[key].items():
            line(f"{key} {k}", s)


if __name__ == "__main__":
    nmc = int(sys.argv[sys.argv.index("--mc") + 1]) if "--mc" in sys.argv else 24
    wall = sys.argv[sys.argv.index("--wall") + 1] if "--wall" in sys.argv else "session"
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "0d"
    if model == "1d":
        os.environ["GM_PLASMA_MODEL"] = "1"          # calibrate.params() and the pool workers (spawn) inherit it
    default_out = "validation.json" if model == "0d" else "validation_1d.json"
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(__file__).with_name("results") / default_out
    rows, g = validate(nmc=nmc, wall=wall)
    out.write_text(json.dumps({"copies": nmc, "wall": wall, "model": model, "groups": g, "rows": rows}, indent=1))
    print_table(g)
    print("wrote", out)
