import sys; sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.shots import load
if __name__ == "__main__":
    shots = [load(n) for n in C.CIRCUIT_SHOTS + C.CIRCUIT_SCOPE_SHOTS]
    P = C.params()
    with Pool(8) as pool:
        for lp in (0, 1):
            rows = C.circuit_residual(P.updated(loop_pickup=lp), shots, detail=True, pool=pool)
            print("loop_pickup", lp, "mean shot rms", round(np.mean([r["rms_V"] for r in rows.values()]), 3), {k: v["rms_V"] for k, v in list(rows.items())[:6]}, flush=True)
