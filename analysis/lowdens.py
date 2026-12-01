import sys, os, json, glob
sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
import calibrate as C
from gm.shots import load
B = [54670, 54778, 54797, 54973, 54974, 54977, 54979, 54982, 54999, 55082, 55096, 55108, 55109, 55116, 55139]
idx = {e["shot"]: e for e in json.load(open("data/conductor_index.json"))}
nG = lambda I: I / 1e6 / (np.pi * 0.085**2) * 1e20
def prof(n, t0, t1):
    s = load(n); tp, ip = s.signal("Ip"); tu, u = s.signal("U_loop")
    tt = np.arange(t0, t1, 0.1e-3)
    I = np.interp(tt, tp, ip); ne = C.measured_ne(n, tt); U = np.interp(tt, tu, u)
    return tt, I, ne, U
print("class B at quench-0.3 ms: shot  ne_lav[1e18]  ne/nG  U  Ip/ne [kA per 1e18]  ses")
xb = []
for n in B:
    if not os.path.exists(f"data/ne/{n}.csv"): continue
    s = load(n); tp, ip = s.signal("Ip"); k = (tp >= s.t_start) & (tp <= s.t_end + 1e-3); tq = tp[k][np.argmax(ip[k])] - 0.3e-3
    _, I, ne, U = prof(n, tq, tq + 1e-4)
    xb.append(ne[0] / nG(I[0])); print(f"  {n} {ne[0]/1e18:5.2f} {ne[0]/nG(I[0]):.3f} {U[0]:5.1f} {I[0]/1e3/(ne[0]/1e18):6.2f}  {idx[n].get('session_number')}")
print("long shots: min over t0+2..t0+10 ms of ne/nG with Ip > 1.5 kA; and Ip/ne max")
rows = []
for f in sorted(glob.glob("data/ne/*.csv")):
    n = int(os.path.basename(f)[:-4]); e = idx.get(n)
    if e is None or not C.bd_usable(e) or e["b_plasma"] == 0: continue
    try: s = load(n)
    except Exception: continue
    if s.signal("Ip") is None or s.t_start is None or s.t_end is None or (s.t_end - s.t_start) < 15e-3: continue
    tt, I, ne, U = prof(n, s.t_start + 2e-3, s.t_start + 10e-3)
    m = I > 1500
    if not m.any(): continue
    r = ne[m] / nG(I[m]); rows.append((n, r.min(), (I[m] / 1e3 / (ne[m] / 1e18)).max(), e.get("session_number")))
R = np.array([r[1:3] for r in rows])
print("  n", len(rows), "min ne/nG p5 %.3f p10 %.3f median %.3f" % tuple(np.percentile(R[:, 0], [5, 10, 50])),
      "| max Ip/ne p50 %.1f p90 %.1f p95 %.1f" % tuple(np.percentile(R[:, 1], [50, 90, 95])))
print("  class B ne/nG median %.3f" % np.median(xb))
print("  long shots below 0.03:", [(r[0], round(r[1], 3), r[3]) for r in rows if r[1] < 0.03])
