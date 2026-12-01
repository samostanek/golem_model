import sys, os, json, glob
sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
import calibrate as C
from gm.shots import load
B = [54670, 54778, 54797, 54973, 54974, 54977, 54979, 54982, 54999, 55082, 55096, 55108, 55109, 55116, 55139]
A = [54801, 54802, 54803, 54828, 54829, 54830, 54987, 54988, 55048]
idx = {e["shot"]: e for e in json.load(open("data/conductor_index.json"))}
MU0, R0, a = 4e-7 * np.pi, 0.4, 0.085
def qa(n, tq, aa=a):
    s = load(n); tb, bt = s.signal("Bt"); tp, ip = s.signal("Ip")
    return 2 * np.pi * aa**2 * np.interp(tq, tb, bt) / (MU0 * R0 * max(np.interp(tq, tp, ip), 1.0)), np.interp(tq, tb, bt), np.interp(tq, tp, ip)
def quench_time(s):
    tp, ip = s.signal("Ip"); k = (tp >= s.t_start) & (tp <= s.t_end + 1e-3)
    i = np.argmax(ip[k]); return tp[k][i]
print("class B: shot  t_q-t0  Ip_kA  Bt_T  q(a=85mm)  dIp/dt [MA/s]")
qs = []
for n in B:
    s = load(n); tq = quench_time(s); q, bt, I = qa(n, tq)
    tp, ip = s.signal("Ip"); slope = (np.interp(tq - 0.5e-3, tp, ip) - np.interp(tq - 2.5e-3, tp, ip)) / 2e-3 / 1e6
    qs.append(q); print(f"  {n} {(tq - s.t_start) * 1e3:5.1f} {I / 1e3:5.2f} {bt:5.3f} {q:5.2f} {slope:5.2f}")
print("median q", np.median(qs))
print("class A:")
for n in A:
    s = load(n); tq = quench_time(s); q, bt, I = qa(n, tq)
    print(f"  {n} {(tq - s.t_start) * 1e3:5.1f} {I / 1e3:5.2f} {bt:5.3f} {q:5.2f}")
# long shots: min q(a=85) over the first 10 ms and at 2.5 kA
print("long shots (>=15 ms): min q(85 mm) in t0..t0+10 ms; q when Ip first passes 2.5 kA; dIp/dt there")
rows = []
for f in sorted(glob.glob("data/*.npz")):
    n = int(os.path.basename(f)[:-4]); e = idx.get(n)
    if e is None or not C.bd_usable(e) or e["b_plasma"] == 0: continue
    try: s = load(n)
    except Exception: continue
    if s.signal("Ip") is None or s.t_start is None or s.t_end is None or (s.t_end - s.t_start) < 15e-3: continue
    tp, ip = s.signal("Ip"); tb, bt = s.signal("Bt")
    k = (tp >= s.t_start + 1e-3) & (tp <= s.t_start + 10e-3)
    q = 2 * np.pi * a**2 * np.interp(tp[k], tb, bt) / (MU0 * R0 * np.maximum(ip[k], 100))
    j = np.where(ip[k] > 2500)[0]
    q25 = q[j[0]] if len(j) else np.nan
    sl = (np.interp(tp[k][j[0]], tp, ip) - np.interp(tp[k][j[0]] - 2e-3, tp, ip)) / 2e-3 / 1e6 if len(j) else np.nan
    rows.append((n, q.min(), q25, sl, (tp[k][j[0]] - s.t_start) * 1e3 if len(j) else np.nan))
R = np.array([r[1:] for r in rows])
print("  n", len(rows), "min q: p10 %.2f median %.2f" % tuple(np.nanpercentile(R[:, 0], [10, 50])),
      "| q at 2.5 kA: p10 %.2f median %.2f" % tuple(np.nanpercentile(R[:, 1], [10, 50])),
      "| dIp/dt at 2.5 kA median %.2f MA/s, t(2.5 kA) median %.1f ms" % (np.nanmedian(R[:, 2]), np.nanmedian(R[:, 3])))
print("  long shots with min q < 3.5:", sum(R[:, 0] < 3.5), "of", len(R))
