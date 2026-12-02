"""Legacy (Dirigent-era) limiter Mirnov coils as a radial-position measurement: census (2026-12-02).

IMPROVEMENTS items 8/9 need a radial position. The Conductor era records none (fast-camera radial centroid does not
follow the column, stage camera). The legacy shots #50000-#54648 often ran LimiterMirnovCoils (four coils at
b = 93 mm, mc1 outboard, mc9 inboard, mc5/mc13 top/bottom) next to the fast cameras. This script checks whether those
coils can calibrate the model's shift. Read-only GETs of golem.fjfi.cvut.cz/shotdir/<N>/ only.

    python analysis/legacy_mirnov.py scan     # which shots ran the coils (Production/Diagnostics_*), PlasmaDetection,
                                              # PositionStabilization switches -> data/legacy_mirnov/index.json
    python analysis/legacy_mirnov.py fetch    # U_mc1/5/9/13 integrated to B (20 us means), basic signals, camera
                                              # centroids of the plasma shots >= 15 ms (or unstabilized >= 8 ms) and of
                                              # the vacuum shots -> data/legacy_mirnov/<N>.npz (not under git, ~120 MB)
    python analysis/legacy_mirnov.py census   # coil health and camera-vs-Mirnov -> results/legacy_mirnov_census.json

Processing: B_c = (1 / A_eff) int U_c dt, A_eff = 3.8e-3 m^2 (as the Dirigent notebook 20_Position_DK.ipynb). The
toroidal-field pickup and offset of each coil are fitted on the same shot before breakdown (0.5 ms to t_start -
0.3 ms) instead of a vacuum shot. r = b (B1 - B9) / (B1 + B9), z = b (B5 - B13) / (B5 + B13).
Health: with the plasma current I (BasicDiagnostics), each coil's median B / (mu0 I / 2 pi b) over Ip > 2 kA must lie in
0.6-1.6 and each opposite pair's mean in 0.85-1.25 (the pair mean is insensitive to the shift at first order; a
broken coil reads ~0, a gain fault 0.3-0.6).

Found (README 2026-12-02): of 497 plasma shots with all four coils, 64 are healthy, 197 read ~1 % of the expected field
on every coil (disconnected, #50305-#54271 in blocks), the rest have one or more coils at 0.2-0.6. On the healthy
shots the camera follows the Mirnov position on a minority only (radial correlation median 0.10, 33 % above 0.5;
vertical median -0.01). So neither gives a radial constraint across shots; the healthy shots give a scale only
(|r| <= 10-15 mm with the radial stabilization on, +10-30 mm in the #502xx block at 9-10 kA).
"""
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

ROOT = "http://golem.fjfi.cvut.cz/shotdir"
HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "data" / "legacy_mirnov"
RANGES = [(50000, 50650), (52800, 54650)]      # where the coils ran (sampled every 100 shots first, 2026-12-02)
B_COIL = 93.0                                 # mm
A_EFF = 3.8e-3


def get(url):
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60)
            return r.text if r.status_code == 200 else None
        except requests.RequestException:
            pass
    return None


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _scan_one(n):
    off = get(f"{ROOT}/{n}/Production/Diagnostics_OffStage")
    if off is None:
        return None
    on = get(f"{ROOT}/{n}/Production/Diagnostics_OnStage") or ""
    if not any("LimiterMirnov" in x for x in (off + " " + on).split()):
        return None
    e = {"shot": n, "camera": "FastCameras" in off + on}
    for k in ("t_plasma_start", "t_plasma_end", "b_plasma"):
        e[k] = num(get(f"{ROOT}/{n}/Diagnostics/PlasmaDetection/Results/{k}"))
    for k in ("main_switch", "radial_switch", "radial_waveform", "vertical_switch", "vertical_waveform"):
        v = get(f"{ROOT}/{n}/Infrastructure/PositionStabilization/Parameters/{k}")
        e["ps_" + k] = v.strip() if v else None
    return e


def scan():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = [n for a, b in RANGES for n in range(a, b)]
    with ThreadPoolExecutor(8) as ex:
        idx = [e for e in ex.map(_scan_one, shots) if e]
    (OUT / "index.json").write_text(json.dumps(idx, indent=0))
    print(len(idx), "shots with LimiterMirnovCoils")


def _arr(text):
    if not text:
        return None
    a = np.genfromtxt(io.StringIO(text), delimiter=",", invalid_raise=False)
    return a[np.isfinite(a).all(axis=1)] if a.ndim == 2 else None


def _fetch_one(n):
    f = OUT / f"{n}.npz"
    if f.exists():
        return n, "cached"
    d = {}
    for k in ("Bt", "U_loop", "Ipch", "Ip", "Ich"):
        a = _arr(get(f"{ROOT}/{n}/Diagnostics/BasicDiagnostics/Results/{k}.csv"))
        if a is not None:
            d[k] = a[::10].astype(np.float32)
    for c in (1, 5, 9, 13):
        a = _arr(get(f"{ROOT}/{n}/Diagnostics/LimiterMirnovCoils/U_mc{c}.csv"))
        if a is None:
            continue
        t, u = a[:, 0], a[:, 1]
        if np.any(t < 0.9e-3):
            u = u - u[t < 0.9e-3].mean()
        B = np.concatenate([[0], np.cumsum(0.5 * (u[1:] + u[:-1]) * np.diff(t))]) / A_EFF
        m = len(t) // 20 * 20
        d[f"mc{c}"] = np.c_[t[:m].reshape(-1, 20).mean(1) * 1e3, B[:m].reshape(-1, 20).mean(1)].astype(np.float32)
    for k in ("CameraRadialPosition", "CameraVerticalPosition"):          # first row is a junk header
        t = get(f"{ROOT}/{n}/Diagnostics/FastCameras/Results/{k}.csv")
        a = _arr("\n".join(t.splitlines()[1:])) if t else None
        if a is not None:
            d[k] = a.astype(np.float32)
    np.savez_compressed(f, **d)
    return n, sorted(d)


def fetch():
    idx = json.loads((OUT / "index.json").read_text())
    sel = []
    for e in idx:
        ts, te = e["t_plasma_start"], e["t_plasma_end"]
        dur = (te - ts) if (ts and te) else 0.0
        if e["b_plasma"] == 0 or (e["b_plasma"] == 1 and (dur >= 15 or (e["ps_main_switch"] == "off" and dur >= 8))):
            sel.append(e["shot"])
    with ThreadPoolExecutor(6) as ex:
        for n, r in ex.map(_fetch_one, sel):
            print(n, r, flush=True)


def mirnov(d, e):
    """t [ms], r, z [mm] and the four pickup-corrected B [T] of a shot."""
    ts = e["t_plasma_start"]
    t = d["mc1"][:, 0]
    Bt = np.interp(t, d["Bt"][:, 0], d["Bt"][:, 1])
    out = {}
    for c in (1, 5, 9, 13):
        y = d[f"mc{c}"][:, 1].astype(float)
        k = (t > 0.5) & (t < ts - 0.3)
        co = np.linalg.lstsq(np.c_[Bt[k], np.ones(k.sum())], y[k], rcond=None)[0]
        out[c] = y - co[0] * Bt - co[1]
    r = (out[1] - out[9]) / (out[1] + out[9]) * B_COIL
    z = (out[5] - out[13]) / (out[5] + out[13]) * B_COIL
    return t, r, z, out


def healthy(rat):
    return (all(0.6 <= abs(x) <= 1.6 for x in rat) and 0.85 <= (abs(rat[0]) + abs(rat[2])) / 2 <= 1.25
            and 0.85 <= (abs(rat[1]) + abs(rat[3])) / 2 <= 1.25)


def census():
    idx = {e["shot"]: e for e in json.loads((OUT / "index.json").read_text())}
    ratios, rows = [], []
    for f in sorted(OUT.glob("*.npz")):
        n = int(f.stem)
        e = idx.get(n)
        d = np.load(f)
        if not e or e["b_plasma"] != 1 or "Bt" not in d or not all(f"mc{c}" in d for c in (1, 5, 9, 13)):
            continue
        t, r, z, out = mirnov(d, e)
        ip = d["Ip"] if "Ip" in d else d["Ipch"]
        I = np.interp(t, ip[:, 0], ip[:, 1]) * 1e3
        ts, te = e["t_plasma_start"], e["t_plasma_end"]
        k = (t > ts + 3) & (t < te - 2) & (I > 2000)
        if k.sum() < 20:
            continue
        B0 = 2e-7 * I[k] / (B_COIL * 1e-3)
        rat = [float(np.median(out[c][k] / B0)) for c in (1, 5, 9, 13)]
        ratios.append([n, e["ps_main_switch"], *[round(x, 3) for x in rat]])
        if not healthy(rat):
            continue
        row = {"shot": n, "stab": e["ps_main_switch"], "dur_ms": round(te - ts, 1)}
        for key, m, nm in (("CameraRadialPosition", r, "r"), ("CameraVerticalPosition", z, "z")):
            if key not in d:
                continue
            c = d[key]
            kc = (c[:, 0] > ts + 3) & (c[:, 0] < te - 1) & (np.abs(c[:, 1]) < 95)
            cm, mm = [], []
            for x in np.arange(ts + 3, te - 1, 1.0):                  # 1 ms medians
                kk = kc & (c[:, 0] >= x) & (c[:, 0] < x + 1)
                if kk.sum() >= 3:
                    cm.append(np.median(c[kk, 1]))
                    mm.append(np.median(m[(t >= x) & (t < x + 1)]))
            if len(cm) >= 5:
                row["camera_corr_" + nm] = round(float(np.corrcoef(cm, mm)[0, 1]), 2)
        kr = (t > ts + 2) & (t < te - 1)
        row["mirnov_r_p5_50_95_mm"] = np.percentile(r[kr], [5, 50, 95]).round(1).tolist()
        rows.append(row)
    dead = [x for x in ratios if max(abs(v) for v in x[2:]) < 0.1]
    cr = [x["camera_corr_r"] for x in rows if "camera_corr_r" in x]
    cz = [x["camera_corr_z"] for x in rows if "camera_corr_z" in x]
    res = {"note": __doc__.split("Found")[0].strip().splitlines()[0],
           "n_plasma_shots_4_coils": len(ratios), "n_healthy": len(rows), "n_all_coils_dead": len(dead),
           "camera_vs_mirnov": {"r_median_corr": float(np.median(cr)), "r_share_above_0p5": float(np.mean(np.array(cr) > 0.5)),
                                "z_median_corr": float(np.median(cz)), "z_share_above_0p5": float(np.mean(np.array(cz) > 0.5)),
                                "n": len(cr)},
           "healthy": rows, "coil_ratios_note": "shot, main_switch, median B/(mu0 I / 2 pi b) of mc1, mc5, mc9, mc13",
           "coil_ratios": ratios}
    (HERE / "results" / "legacy_mirnov_census.json").write_text(json.dumps(res, indent=0))
    print({k: v for k, v in res.items() if k not in ("healthy", "coil_ratios")})


if __name__ == "__main__":
    {"scan": scan, "fetch": fetch, "census": census}[sys.argv[1]]()
