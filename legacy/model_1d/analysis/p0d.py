import sys, json; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
from multiprocessing import Pool
import calibrate as C
if __name__ == "__main__":
    with Pool(8) as p:
        out = p.map(C._plasma1d_one, [(C.params_0d(), n) for n in C.PLASMA_SHOTS])
    rows = [r for _, r in out]
    med = [float(np.median([x[i] for x in rows if x[i] is not None])) for i in range(1, 5)]
    cost = float(0.5 * np.sum(np.concatenate([r for r, _ in out]) ** 2))
    f = "gm/fitted_1d.json"; d = json.load(open(f)); pr = d["report"]["plasma1d"]
    pr["per_shot_0d"], pr["median_0d"], pr["cost_0d"] = rows, med, cost
    pr["note_0d"] = "round 5: 0D = gm/fitted.json alone (calibrate.params_0d); before, the 1D overlay with plasma_model 0"
    json.dump(d, open(f, "w"), indent=1)
    print("0D median", med, "cost", cost, "| 1D median", pr["median_1d"], "cost", pr["cost"])
