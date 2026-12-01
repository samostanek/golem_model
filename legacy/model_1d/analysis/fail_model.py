import os, sys, json
os.environ.setdefault("GM_PLASMA_MODEL", "1")
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.shots import load
from gm.simulate import run
SHOTS = [54670, 54778, 54797, 54801, 54802, 54803, 54828, 54829, 54830, 54973, 54974, 54977, 54979, 54982, 54987, 54988,
         54999, 55048, 55081, 55082, 55096, 55100, 55108, 55109, 55116, 55139]
EXTRA = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in sys.argv[1:]}
def one(n):
    s = load(n)
    sc, _ = C.as_run(s, C.scenario_of(s, record_ms=s.t_cd * 1e3 + 30))
    P = C.shot_params(C.params(), n)
    if EXTRA:
        P = P.updated(**{k: (int(v) if k.endswith("model") else v) for k, v in EXTRA.items()})
    r = run(sc, P, h=C.H)
    tr, t = r.traces, r.t
    if r.t_start is None:
        return (n, C.session_map().get(n), "no bd")
    te = r.t_end or t[-1]
    k = (t >= r.t_start) & (t <= min(te, r.t_start + 12e-3))
    i = np.argmax(tr["Ip"][k]); ip = tr["Ip"][k][i]; ne = tr["ne"][k][i]
    nG = ip / 1e6 / (np.pi * 0.085**2) * 1e20
    kmax = (t >= r.t_start) & (t <= te)
    return (n, C.session_map().get(n), round(r.duration_ms, 1), r.end_reason[:28], round(ip / 1e3, 2), f"{ne:.2g}",
            round(ne / nG, 2), round(float(tr["ne"][kmax].max()), -16) / 1e18, C.session_known(n),
            round(float(np.nanmax(tr["Prad"][kmax] / np.maximum(tr["Pohm"][kmax], 1))), 2))
if __name__ == "__main__":
    with Pool(8) as p:
        for row in p.map(one, SHOTS):
            print(row, flush=True)
