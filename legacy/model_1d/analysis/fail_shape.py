import os, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.montecarlo import run_many
def chunk(seed):
    P = C.repeat_params(C.params())
    out = []
    for r in run_many(C.repeat_scenario(), 30, P, seed=seed):
        if r.duration_ms < 10:
            k = (r.t >= (r.t_start or 0)) & (r.t <= (r.t_end or r.t[-1]))
            ipm = float(r.traces["Ip"][k].max()) / 1e3 if k.any() else 0.0
            i_end = np.searchsorted(r.t, (r.t_end or r.t[-1]) - 0.3e-3)
            out.append((round(r.duration_ms, 2), round(ipm, 2), round(float(r.traces["U_loop"][i_end]), 1), r.end_reason))
    return out
if __name__ == "__main__":
    with Pool(8) as p:
        rows = sum(p.map(chunk, range(2000, 2008)), [])
    print("model:", os.environ.get("GM_PLASMA_MODEL"), "failed copies", len(rows), "of 240")
    for r in rows[:25]: print("  ", r)
