"""Exploratory: least-squares fit of the 1D plasma on the stage-plasma shots (Ip, U_loop from start to t_end - 1 ms).
usage: fit_1d.py NAME[:lo:hi:log] ... [--fixed k=v ...] [--model 0|1]
"""
import json
import sys
from multiprocessing import Pool

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import calibrate as C
from gm.params import default_params
from gm.simulate import run


def resid_one(args):
    n, over = args
    P = default_params().updated(**over)
    s = C.load(n)
    sc, _ = C.as_run(s, C.scenario_of(s))
    res = run(sc, C.shot_params(P, n), h=C.H, overrides=C.NO_END)
    t = res.t
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = C.plasma_start(s), s.t_end - 1e-3
    k = (t >= t0) & (t <= t1)
    e_ip = (res.traces["Ip"][k] - np.interp(t[k], tp, ip)) / 1e3
    e_u = (res.traces["U_loop"][k] - np.interp(t[k], tu, u)) / 0.5
    ramp = t[k] <= t0 + 0.02
    nn = max(k.sum() // 20, 1)
    r = np.concatenate([e_ip[::20] / np.sqrt(nn), 0.5 * e_u[::20] / np.sqrt(nn)])
    stats = (float(np.sqrt(np.mean(e_ip[ramp] ** 2))), float(np.sqrt(np.mean(e_ip[~ramp] ** 2))) if (~ramp).any() else 0.0,
             float(np.sqrt(np.mean((0.5 * e_u[ramp]) ** 2))), float(np.sqrt(np.mean((0.5 * e_u) ** 2))))
    return r, stats


def main():
    args = sys.argv[1:]
    fixed, specs, model = {}, [], 1
    i = 0
    while i < len(args):
        if args[i] == "--fixed":
            i += 1
            while i < len(args) and "=" in args[i]:
                k, v = args[i].split("="); fixed[k] = float(v); i += 1
            continue
        if args[i] == "--model":
            model = int(args[i + 1]); i += 2; continue
        p = args[i].split(":")
        specs.append((p[0], float(p[1]), float(p[2]), len(p) > 3 and p[3] == "log")); i += 1
    base = dict(plasma_model=model, **fixed)
    P0 = default_params().updated(**base)
    names = [s[0] for s in specs]
    x0 = [np.log(getattr(P0.plasma, n)) if lg else getattr(P0.plasma, n) for n, lo, hi, lg in specs]
    lb = [np.log(lo) if lg else lo for n, lo, hi, lg in specs]
    ub = [np.log(hi) if lg else hi for n, lo, hi, lg in specs]
    x0 = np.clip(x0, np.array(lb) + 1e-6, np.array(ub) - 1e-6)
    shots = list(C.PLASMA_SHOTS)
    pool = Pool(8)

    def over(x):
        o = dict(base)
        for (n, lo, hi, lg), v in zip(specs, x):
            o[n] = float(np.exp(v)) if lg else float(v)
        return o

    def f(x):
        out = pool.map(resid_one, [(n, over(x)) for n in shots])
        return np.concatenate([r for r, _ in out])

    def report(x, tag):
        out = pool.map(resid_one, [(n, over(x)) for n in shots])
        st = np.array([s for _, s in out])
        print(tag, {k: round(v, 4) for k, v in over(x).items() if k in names},
              "cost %.3f" % (0.5 * np.sum(np.concatenate([r for r, _ in out]) ** 2)),
              "| median Ip ramp %.2f late %.2f kA, U ramp %.2f all %.2f V" % tuple(np.median(st, axis=0)))
        return st

    report(x0, "start")
    if names:
        r = least_squares(f, x0, bounds=(lb, ub), diff_step=0.03, x_scale=1.0, max_nfev=60)
        st = report(r.x, "fit  ")
        print(json.dumps({"names": names, "x": over(r.x), "per_shot": st.round(3).tolist()}))
    pool.close()


if __name__ == "__main__":
    main()
