"""Validate the 0D and the 1D model against one day's shots (all cached Conductor shots started on that date).

    python validate_day.py run  --model 0d [--date 2026-11-30] [--mc 24]
    python validate_day.py run  --model 1d [--date 2026-11-30] [--mc 24]

Per shot, as validate.py (Session known: the shot's Session wall inventory, confinement and impurity factors):
nominal-run Ip / U_loop misfit, start and end times, and N Monte Carlo copies for the failure fraction and the PIT.
Added here: the ne misfit against the interferometer (model line average against ne_lav, pre-trigger offset
removed), and the nominal traces of every shot (0.1 ms) plus, for 1D, the profiles every 1 ms, for plot_day.py.

Writes results/day_<date>/<model>.json and results/day_<date>/traces_<model>.npz. Reads cached shots only
(fetch_shots.py first if the day is not cached). Nothing touches the machine.
"""
import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def day_shots(date):
    idx = json.loads((HERE / "data" / "conductor_index.json").read_text())
    if date is None:
        date = max((e.get("started_at") or "")[:10] for e in idx)
    return date, [e["shot"] for e in idx if (e.get("started_at") or "").startswith(date)]


GROUPS = ("no probe", "probe, stabilization on", "probe, Techrons off")


def group_of(r):
    """The day's three hardware states, from the discharge comment (validate.hardware_note, calibrate.as_run)."""
    if r.get("note") != "probe":
        return GROUPS[0]
    return GROUPS[2] if r.get("as_run") else GROUPS[1]


def traces_one(args):
    """Nominal run of one shot (as validate.score_shot runs it) -> downsampled traces, profiles, ne misfit."""
    import calibrate as C
    from gm.shots import load
    from gm.simulate import run
    P, n = args
    s = load(n)
    P = C.shot_params(P, n)
    tp, _ = s.signal("Ip")
    sc, note = C.as_run(s, C.scenario_of(s, record_ms=float(tp[-1]) * 1e3))
    r = run(sc, P, h=C.H)
    k = slice(None, None, 4)                         # 25 us -> 0.1 ms
    out = {"t": r.t[k]}
    for key in ("Ip", "U_loop", "ne", "Te", "Te_avg", "q", "q0", "li", "phi", "r_mm", "z_mm", "Pohm", "Prad", "Ich"):
        out[key] = r.traces[key][k]
    extra = {"t_start": r.t_start, "t_end": r.t_end, "end_reason": r.end_reason, "as_run": note}
    ne_row = {}
    if s.t_start and s.t_end and s.duration_ms >= 5:
        t = np.arange(C.plasma_start(s) + 1e-3, s.t_end - 1e-3, 0.5e-3)
        m = C.measured_ne(n, t)
        if m is not None and len(t) > 4:
            e = np.interp(t, r.t, r.traces["ne"]) - m
            ne_row = {"ne_rms_1e18": round(float(np.sqrt(np.mean(e ** 2))) / 1e18, 3),
                      "ne_bias_1e18": round(float(np.mean(e)) / 1e18, 3),
                      "ne_mean_meas_1e18": round(float(np.mean(m)) / 1e18, 3)}
    prof = r.profiles
    return n, out, extra, ne_row, prof


def cmd_run(a):
    if a.model == "1d":
        os.environ["GM_PLASMA_MODEL"] = "1"          # before anything reads params; spawned workers inherit it
    import calibrate as C
    import validate as V
    date, shots = day_shots(a.date)
    from gm.shots import load
    usable = []
    for n in shots:
        try:
            s = load(n)
        except FileNotFoundError:
            print("not cached:", n)
            continue
        if s.params and V.usable(s):
            usable.append(n)
    print(f"{date}: {len(shots)} shots, {len(usable)} usable ({a.model})")
    out_dir = HERE / "results" / f"day_{date}"
    out_dir.mkdir(parents=True, exist_ok=True)
    P = C.params()
    with Pool(8) as pool:
        rows = pool.map(V.score_shot, [(P, n, a.mc, "session") for n in usable], chunksize=1)
        tr = pool.map(traces_one, [(P, n) for n in usable], chunksize=1)
    cal, ses = V.calibration_shots(), V.sessions()
    for r in rows:
        r["calibration"] = r["shot"] in cal
        r["session"] = ses.get(r["shot"])
        r["group"] = group_of(r)
    g = {"all": V.summarize(rows)}
    for name in GROUPS:
        sub_rows = [r for r in rows if r["group"] == name]
        if sub_rows:
            g[name] = V.summarize(sub_rows)
    by = {r["shot"]: r for r in rows}
    arrays = {}
    for n, out, extra, ne_row, prof in tr:
        by[n].update(ne_row)
        by[n]["model_t_end_ms"] = None if extra["t_end"] is None else round(extra["t_end"] * 1e3, 2)
        for key, v in out.items():
            arrays[f"{n}/{key}"] = v.astype(np.float32)
        if prof:
            arrays[f"{n}/prof_t"] = prof["t"].astype(np.float32)
            arrays[f"{n}/prof_r"] = prof["r"].astype(np.float32)
            for key in ("T", "j", "q", "ne"):
                arrays[f"{n}/prof_{key}"] = prof[key].astype(np.float32)
    np.savez_compressed(out_dir / f"traces_{a.model}.npz", **arrays)
    (out_dir / f"{a.model}.json").write_text(json.dumps({"date": date, "model": a.model, "copies": a.mc,
                                                         "groups": g, "rows": rows}, indent=1))
    for k, v in g.items():
        print(k, v)
    print("wrote", out_dir)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", choices=("0d", "1d"), default="0d")
    r.add_argument("--date", default=None, help="YYYY-MM-DD (default: the latest date in data/conductor_index.json)")
    r.add_argument("--mc", type=int, default=24)
    a = ap.parse_args()
    cmd_run(a)
