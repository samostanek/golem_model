import os, sys, time
os.environ["GM_PLASMA_MODEL"] = "1"
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.simulate import run

def one(args):
    Y, tz = args
    P = C.repeat_params(C.params()).updated(imp_model=1, wall_yield=Y, tau_Z=tz)
    t0 = time.time()
    r = run(C.repeat_scenario(), P, h=C.H)
    tr = r.traces; t = r.t
    te = r.t_end if r.t_end else t[-1]
    k = (t >= (r.t_start or 0)) & (t <= te)
    ip_end = float(np.interp(te - 0.2e-3, t, tr["Ip"])) / 1e3 if r.t_start else 0
    u_end = float(np.max(tr["U_loop"][(t > te - 0.5e-3) & (t <= te)])) if r.t_start else 0
    fz = float(np.interp(te - 0.2e-3, t, tr["f_Z"]))
    ne = float(np.interp(te - 0.2e-3, t, tr["ne"]))
    return (Y, tz, round(r.duration_ms, 2), r.end_reason[:30], round(ip_end, 2), round(u_end, 1), round(fz, 3), f"{ne:.2g}",
            round(r.summary.get("Ip_max_kA") or 0, 2), round(time.time() - t0, 1))

if __name__ == "__main__":
    tz = float(sys.argv[1]) if len(sys.argv) > 1 else 5e-3
    Ys = [0, 0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3]
    with Pool(8) as p:
        for row in p.map(one, [(Y, tz) for Y in Ys]):
            print(row, flush=True)
