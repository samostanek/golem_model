import sys, json, glob, os
sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
from gm.shots import load
import calibrate as C
idx = {e["shot"]: e for e in json.load(open("data/conductor_index.json"))}
rows = []
for f in sorted(glob.glob("data/*.npz")):
    n = int(os.path.basename(f)[:-4])
    try:
        s = load(n)
    except Exception:
        continue
    e = idx.get(n)
    if e is None or not C.bd_usable(e) or e["b_plasma"] == 0:
        continue
    ip, u = s.signal("Ip"), s.signal("U_loop")
    if ip is None or not os.path.exists(f"data/ne/{n}.csv"):
        continue
    t0, t1 = s.t_start, s.t_end
    if t0 is None or t1 is None:
        continue
    dur = (t1 - t0) * 1e3
    # at the end (0.5 ms before) or at t0+6 ms for long shots
    kk = (ip[0] >= t0) & (ip[0] <= (t1 if dur < 10 else t0 + 6e-3))
    tq = float(ip[0][kk][np.argmax(ip[1][kk])]) if kk.any() else t0
    tpk = (tq - t0) * 1e3
    I = float(np.interp(tq, *ip)); N = float(C.measured_ne(n, tq)); U = float(np.interp(tq, *u))
    nG = abs(I) / 1e6 / (np.pi * 0.085**2) * 1e20
    rows.append((n, e.get("session_number"), round(dur, 1), round(I / 1e3, 2), f"{N:.2g}", round(N / nG, 2) if nG > 0 else None, round(U, 1), round(tpk, 1)))
short = [r for r in rows if r[2] < 10]; long_ = [r for r in rows if r[2] >= 10]
print("shot ses dur_ms Ip_kA ne_lav ne/nG U t_peak-t0  (at the Ip peak; long shots: peak before t0+6 ms)")
print("SHORT", len(short)); [print(" ", r) for r in short]
print("LONG", len(long_), "ne/nG at t0+6 ms: median", np.median([r[5] for r in long_ if r[5] is not None]),
      "p90", np.percentile([r[5] for r in long_ if r[5] is not None], 90))
print("short ne/nG median", np.median([r[5] for r in short if r[5] is not None]))
