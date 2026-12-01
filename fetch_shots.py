"""Download the reference shots the model is calibrated against (read-only HTTP GETs).

Caches, per shot, the processed basic-diagnostics signals, the plasma-detection
scalars and the request/readback values into data/<shot>.npz + data/<shot>.json, the
fast-camera position (data/position/) and any real_time_pid capture (data/rtp/).
Usage:  python fetch_shots.py [shot ...]      the default set, or the given shots
        python fetch_shots.py --index         scan every Conductor-era shot (54649 on) into data/conductor_index.json
        python fetch_shots.py --stabilized    fetch every indexed shot that ran current or position stabilization
                                              (not yet cached; --refresh fetches the cached ones again too)
        python fetch_shots.py --sessions      add session_number, shift_number, started_at to every index entry
        python fetch_shots.py --density       interferometry ne_lav of every cached shot that ran it, 0.1 ms means,
                                              into data/ne/<shot>.csv (t [ms], ne_lav [m^-3])
"""
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

ROOT = "http://golem.fjfi.cvut.cz/shotdir"
DATA = Path(__file__).with_name("data")

# Calibration and validation set (see README.md for why each one is here).
DEFAULT_SHOTS = [
    55094, 55118, 55075, 55074, 55009, 54785, 55039, 54741, 55048, 55050,
    54734, 54999, 55064, 55099, 54649,
    55105, 55106, 55107, 55108, 55109, 55110, 55111, 55112, 55113, 55114, 55115, 55116, 55117,
    54891, 54892, *range(54967, 54985),    # real_time_pid shots; 54969-54984 record the AE Techron current
]
SIGNALS = ["U_loop", "Ip", "Bt", "Ich"]
SCALARS = ["t_plasma_start", "t_plasma_end", "t_plasma_duration", "b_plasma"]
OPERATION = ["U_Bt_final", "U_CD_final", "U_bt_discharge_request", "U_cd_discharge_request",
             "p_working_gas_discharge_request", "p_chamber_pressure_predischarge",
             "t_bt_discharge_request", "t_cd_discharge_request"]


def get(url):
    r = requests.get(url, timeout=60)
    return r.text if r.status_code == 200 else None


def number(text):
    try:
        return float(text.strip())
    except (AttributeError, ValueError):
        return None


def fetch(shot):
    meta = {"shot": shot}
    arrays = {}
    for name in SIGNALS:
        text = get(f"{ROOT}/{shot}/Diagnostics/BasicDiagnostics/Results/{name}.csv")
        if text:
            a = np.loadtxt(io.StringIO(text), delimiter=",", ndmin=2)
            arrays[name] = a.astype(np.float32)
    for name in SCALARS:
        meta[name] = number(get(f"{ROOT}/{shot}/Diagnostics/PlasmaDetection/Results/{name}"))
    for name in OPERATION:
        meta[name] = number(get(f"{ROOT}/{shot}/Operation/Discharge/{name}"))
    text = get(f"{ROOT}/{shot}/conductor/discharge.json")
    if text:
        d = json.loads(text)
        meta["outcome"] = d.get("outcome")
        meta["comment"] = d.get("comment")
        meta["parameters"] = d.get("parameters")
        meta["modules"] = d.get("modules_participating")
        meta.update(session_of(d))
    pos = DATA / "position"
    pos.mkdir(exist_ok=True)
    for name in ("CameraRadialPosition.csv", "CameraVerticalPosition.csv"):        # first row is a junk header
        text = get(f"{ROOT}/{shot}/Diagnostics/FastCameras/Results/{name}")
        if text:
            (pos / f"{shot}_{name}").write_text(text)
    text = get(f"{ROOT}/{shot}/Diagnostics/LimiterMirnovCoils/plasma_position.csv")   # legacy Dirigent era only
    if text:
        (pos / f"{shot}_plasma_position.csv").write_text(text)
    rtp = DATA / "rtp"
    rtp.mkdir(exist_ok=True)
    for name in ("acquisition.csv", "stabilization-acquisition.csv"):
        text = get(f"{ROOT}/{shot}/conductor/modules/infrastructure/real_time_pid/{name}")
        if text:
            (rtp / f"{shot}_{name}").write_text(text)
    np.savez_compressed(DATA / f"{shot}.npz", **arrays)
    (DATA / f"{shot}.json").write_text(json.dumps(meta, indent=1))
    return meta, arrays


FIRST_CONDUCTOR = 54649            # production Conductor since 2026-11-02 (KB golem/overview.md)
INDEX = DATA / "conductor_index.json"


def index_entry(shot):
    """What a shot was asked for and what it gave: discharge.json, plasma detection, bank readbacks. None if no record."""
    text = get(f"{ROOT}/{shot}/conductor/discharge.json")
    if not text:
        return None
    d = json.loads(text)
    par = d.get("parameters") or {}
    mods = d.get("modules_participating") or []
    e = {"shot": shot, "outcome": d.get("outcome"), "comment": d.get("comment"), "parameters": par, "modules": mods,
         **session_of(d)}
    for name in SCALARS:
        e[name] = number(get(f"{ROOT}/{shot}/Diagnostics/PlasmaDetection/Results/{name}"))
    for name in ("U_Bt_final", "U_CD_final", "p_chamber_pressure_predischarge"):
        e[name] = number(get(f"{ROOT}/{shot}/Operation/Discharge/{name}"))

    def on(key):
        return f"infrastructure.{key}" in mods and (par.get(f"infrastructure.{key}") or {}).get("main_switch", "on") == "on"
    rtp = par.get("infrastructure.real_time_pid") or {}
    e["current_stab"] = on("current_stabilization")
    e["position_stab"] = on("position_stabilization")
    e["real_time_pid"] = "infrastructure.real_time_pid" in mods
    e["bitstream"] = rtp.get("FPGA_bitstream_version")
    return e


def session_of(d):
    """Conductor Session and shift of a discharge.json, and when it started (UTC)."""
    return {"session_number": d.get("session_number"), "shift_number": d.get("shift_number"),
            "started_at": d.get("started_at")}


def add_sessions():
    """Session/shift/start time for every index entry (one discharge.json GET per shot)."""
    idx = json.loads(INDEX.read_text())

    def one(e):
        text = get(f"{ROOT}/{e['shot']}/conductor/discharge.json")
        return session_of(json.loads(text)) if text else {}
    with ThreadPoolExecutor(6) as ex:
        for e, extra in zip(idx, ex.map(one, idx)):
            e.update(extra)
    INDEX.write_text(json.dumps(idx, indent=0))
    return idx


NE_DIR = DATA / "ne"


def fetch_density(shot, dt_ms=0.1):
    """Line-averaged density of one shot as 0.1 ms means (the raw file is ~2.5 MB at 2 us). False if none."""
    text = get(f"{ROOT}/{shot}/Diagnostics/Interferometry/Results/ne_lav.csv")
    if not text:
        return False
    a = np.loadtxt(io.StringIO(text), delimiter=",", ndmin=2)
    a = a[np.isfinite(a).all(axis=1)]
    k = np.floor(a[:, 0] / dt_ms).astype(int)
    edges = np.r_[0, np.nonzero(np.diff(k))[0] + 1, len(k)]
    t = np.array([a[i:j, 0].mean() for i, j in zip(edges, edges[1:])])
    ne = np.array([a[i:j, 1].mean() for i, j in zip(edges, edges[1:])])
    NE_DIR.mkdir(exist_ok=True)
    np.savetxt(NE_DIR / f"{shot}.csv", np.column_stack([t, ne]), delimiter=",", fmt="%.4f,%.4e")
    return True


def build_index(last=None):
    """Scan from FIRST_CONDUCTOR until 20 shots in a row have no record (read-only GETs, 6 at a time)."""
    out, shot, misses = [], FIRST_CONDUCTOR, 0
    with ThreadPoolExecutor(6) as ex:
        while misses < 20 and (last is None or shot <= last):
            batch = list(range(shot, shot + 30))
            for e in ex.map(index_entry, batch):
                if e is None:
                    misses += 1
                else:
                    misses = 0
                    out.append(e)
            shot += 30
    INDEX.write_text(json.dumps(out, indent=0))
    return out


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    if "--index" in sys.argv:
        idx = build_index()
        print(len(idx), "shots", idx[0]["shot"], "-", idx[-1]["shot"],
              "current", sum(e["current_stab"] for e in idx), "position", sum(e["position_stab"] for e in idx),
              "real_time_pid", sum(e["real_time_pid"] for e in idx))
        sys.exit()
    if "--sessions" in sys.argv:
        idx = add_sessions()
        print(len(idx), "shots in", len({e.get("session_number") for e in idx}), "Sessions")
        sys.exit()
    if "--density" in sys.argv:
        shots = sorted(int(f.stem) for f in DATA.glob("5*.npz"))
        shots = [n for n in shots if "diagnostics.interferometry" in (json.loads((DATA / f"{n}.json").read_text()).get("modules") or [])
                 and ("--refresh" in sys.argv or not (NE_DIR / f"{n}.csv").exists())]
        with ThreadPoolExecutor(4) as ex:
            got = list(ex.map(fetch_density, shots))
        print(sum(got), "of", len(shots), "shots with interferometry")
        sys.exit()
    if "--stabilized" in sys.argv:
        idx = json.loads(INDEX.read_text())
        shots = [e["shot"] for e in idx if (e["current_stab"] or e["position_stab"] or e["real_time_pid"])
                 and ("--refresh" in sys.argv or not (DATA / f"{e['shot']}.npz").exists())]
    else:
        shots = [int(s) for s in sys.argv[1:]] or DEFAULT_SHOTS
    for shot in shots:
        meta, arrays = fetch(shot)
        print(shot, {k: meta.get(k) for k in ("U_Bt_final", "U_CD_final", "t_plasma_duration")},
              sorted(arrays))
