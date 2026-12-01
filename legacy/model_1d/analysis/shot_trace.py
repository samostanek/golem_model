import os, sys
os.environ.setdefault("GM_PLASMA_MODEL", "1")
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.shots import load
from gm.simulate import run
n = int(sys.argv[1])
cases = [dict(kv.split("=") for kv in c.split(";")) if c else {} for c in sys.argv[2:]]
def one(case):
    s = load(n)
    sc, _ = C.as_run(s, C.scenario_of(s, record_ms=s.t_cd * 1e3 + 25))
    P = C.shot_params(C.params(), n)
    kw = {k: (int(float(v)) if k.endswith("model") else float(v)) for k, v in case.items()}
    if "inv_mult" in kw:
        kw["wall_inventory"] = P.plasma.wall_inventory * kw.pop("inv_mult")
    P = P.updated(**kw)
    r = run(sc, P, h=C.H)
    tr, t = r.traces, r.t
    out = [f"\n{case} inv {P.plasma.wall_inventory:.3g}: {r.duration_ms:.2f} ms, {r.end_reason}"]
    for dtm in [0.5, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15]:
        tt = r.t_start + dtm * 1e-3
        if r.t_end and tt > r.t_end + 0.5e-3: break
        i = np.searchsorted(t, tt)
        out.append(f"  {dtm:4.1f} Ip {tr['Ip'][i]/1e3:5.2f} U {tr['U_loop'][i]:5.1f} Te0 {tr['Te'][i]:5.0f} fZ {tr['f_Z'][i]:.3f} ne {tr['ne'][i]:.2e} n/nG {tr['ne'][i]/max(tr['Ip'][i]/1e6/(np.pi*0.085**2)*1e20,1):.2f} Prad/Pohm {tr['Prad'][i]/max(tr['Pohm'][i],1):5.2f}")
    return "\n".join(out)
if __name__ == "__main__":
    s = load(n); tp, ip = s.signal("Ip"); tt = s.t_start + np.array([0.5, 1, 2, 3, 4, 5, 6, 7, 8]) * 1e-3
    print("measured", n, "dur", round(s.duration_ms, 1), "Ip", np.round(np.interp(tt, tp, ip) / 1e3, 2), "ne", np.round(C.measured_ne(n, tt) / 1e18, 2))
    with Pool(8) as p:
        for o in p.map(one, cases):
            print(o, flush=True)
