"""Where 1D round 5 loses to 0D: the held-out misfit split by phase and by time since breakdown (design-takeaways §6
step 2). Run from golem_model/legacy/model_1d/:

    python analysis/paired_phase.py            # runs both models (nominal, as validate.py), writes results/paired_phase.json
    python analysis/paired_phase.py --report   # only the tables, from results/paired_phase.json
    --out name.json                            # another file in results/ (the round-5 run is results/history/paired_phase_round5.json)

Each held-out shot of `paired.py` (not calibration, no probe, a plasma >= 5 ms) is run nominally with 0D
(gm/fitted.json) and with 1D (GM_PLASMA_MODEL=1, gm/fitted_1d.json on top), both with the shot's Session as in
validate.py. The window is validate.py's: measured start to 1 ms before the measured end. Phases, from the measured Ip:
  start   t0 .. t0 + 3 ms (burn-through)
  ramp    t0 + 3 ms .. first time Ip reaches 90 % of its peak
  flat    .. last time Ip is above 90 % of its peak
  decay   .. t_end - 1 ms
Per shot and phase: rms and mean of the model - measured error of Ip and U_loop, and the share of the window's squared
error. Also: the same in 2 ms bins of t - t0, and whether the model had ended (Ip error = -measured) in that bin.
"""
import json
import os
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
OUT = ROOT / "results" / (sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "paired_phase.json")
PHASES = ("start", "ramp", "flat", "decay")
BIN_MS = 2.0
N_BINS = 30


def held_out_shots():
    r1 = {r["shot"]: r for r in json.load(open("results/history/validation_1d_round5.json"))["rows"]}   # fixed shot set
    r0 = {r["shot"]: r for r in json.load(open("results/validation.json"))["rows"]}
    return sorted(n for n, r in r1.items() if not r["calibration"] and not r.get("note") and n in r0
                  and r.get("ip_rms_kA") is not None and r0[n].get("ip_rms_kA") is not None)


def phase_edges(t, ip, t0, t_end):
    k = (t >= t0) & (t <= t_end - 1e-3)
    tk, ik = t[k], ip[k]
    peak = ik.max()
    above = np.nonzero(ik >= 0.9 * peak)[0]
    t_rise, t_fall = tk[above[0]], tk[above[-1]]
    t_s = min(t0 + 3e-3, t_rise)
    return [t0, t_s, max(t_s, t_rise), max(t_s, t_fall), t_end - 1e-3]


def one(n):
    import calibrate as C
    from gm.shots import load
    from gm.simulate import run
    s = load(n)
    P = C.shot_params(C.params(), n)
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    sc, _ = C.as_run(s, C.scenario_of(s, record_ms=float(tp[-1]) * 1e3))
    r = run(sc, P, h=C.H)
    t0 = C.plasma_start(s)
    k = (r.t >= t0) & (r.t <= s.t_end - 1e-3)
    t = r.t[k]
    ip_m = np.interp(t, tp, ip)
    e_ip = r.traces["Ip"][k] - ip_m
    e_u = r.traces["U_loop"][k] - np.interp(t, tu, u)
    ended = (r.t_end is not None) & (t > (r.t_end or 1.0))
    edges = phase_edges(t, ip_m, t0, s.t_end)
    out = {"shot": n, "ip_rms_kA": float(np.sqrt(np.mean(e_ip ** 2))) / 1e3, "u_rms_V": float(np.sqrt(np.mean(e_u ** 2))),
           "n": int(len(t)), "edges_ms": [round((x - t0) * 1e3, 2) for x in edges], "phase": {}, "bins": []}
    for i, ph in enumerate(PHASES):
        m = (t >= edges[i]) & (t < edges[i + 1]) if i < 3 else (t >= edges[i]) & (t <= edges[i + 1])
        if m.sum() < 4:
            out["phase"][ph] = None
            continue
        out["phase"][ph] = {"n": int(m.sum()), "dur_ms": round((edges[i + 1] - edges[i]) * 1e3, 2),
                            "ip_rms_kA": float(np.sqrt(np.mean(e_ip[m] ** 2))) / 1e3, "ip_bias_kA": float(np.mean(e_ip[m])) / 1e3,
                            "u_rms_V": float(np.sqrt(np.mean(e_u[m] ** 2))), "u_bias_V": float(np.mean(e_u[m])),
                            "ip_sse_share": float(np.sum(e_ip[m] ** 2) / np.sum(e_ip ** 2)),
                            "u_sse_share": float(np.sum(e_u[m] ** 2) / np.sum(e_u ** 2)),
                            "ended_frac": float(np.mean(ended[m]))}
    for b in range(N_BINS):
        m = (t >= t0 + b * BIN_MS * 1e-3) & (t < t0 + (b + 1) * BIN_MS * 1e-3)
        out["bins"].append(None if m.sum() < 4 else
                           {"ip_rms_kA": float(np.sqrt(np.mean(e_ip[m] ** 2))) / 1e3, "ip_bias_kA": float(np.mean(e_ip[m])) / 1e3,
                            "u_rms_V": float(np.sqrt(np.mean(e_u[m] ** 2))), "u_bias_V": float(np.mean(e_u[m])),
                            "ended": bool(np.any(ended[m]))})
    out["model_end_ms"] = None if r.t_end is None else round((r.t_end - t0) * 1e3, 2)
    out["meas_end_ms"] = round((s.t_end - t0) * 1e3, 2)
    out["end_reason"] = r.end_reason
    return out


def run_model(model, shots):
    os.environ["GM_PLASMA_MODEL"] = "1" if model == "1d" else "0"
    with get_context("spawn").Pool(8) as pool:        # spawn: the workers read GM_PLASMA_MODEL at import
        return pool.map(one, shots, chunksize=1)


# ------------------------------------------------------------------ report
def wilcoxon_p(d):
    from scipy.stats import wilcoxon
    d = np.asarray(d)
    return float(wilcoxon(d).pvalue) if np.any(d != 0) and len(d) > 5 else float("nan")


def boot_ci(d, rng):
    bs = [np.median(rng.choice(d, len(d))) for _ in range(2000)]
    return np.percentile(bs, 5), np.percentile(bs, 95)


def report(data):
    rng = np.random.default_rng(0)
    A = {r["shot"]: r for r in data["0d"]}
    B = {r["shot"]: r for r in data["1d"]}
    rows = {r["shot"]: r for r in json.load(open("results/history/validation_1d_round5.json"))["rows"]}
    shots = sorted(set(A) & set(B))
    print(f"held-out shots: {len(shots)}")
    # reproduction of validate.py's nominal numbers
    for key, src in (("ip_rms_kA", "validation.json"), ("u_rms_V", "validation.json")):
        v0 = {r["shot"]: r for r in json.load(open("results/" + src))["rows"]}
        dd = [abs(A[n][key] - v0[n][key]) for n in shots]
        dd1 = [abs(B[n][key] - rows[n][key]) for n in shots]
        print(f"  vs stored {key} (0D: validation.json; 1D: round 5): max |diff| 0D {max(dd):.4f}, 1D {max(dd1):.4f}")

    print("\nBy phase (1D - 0D, paired; negative = 1D better). medians over shots with the phase")
    print(f"{'phase':7s} {'n':>4s} {'dur ms':>7s} | {'U rms 0D':>8s} {'1D':>6s} {'d med':>7s} {'90% CI':>16s} {'1D worse':>8s} {'p':>6s}"
          f" | {'U bias 0D':>9s} {'1D':>6s} | {'Ip rms 0D':>9s} {'1D':>6s} {'d med':>7s} {'1D worse':>8s} | {'Ip bias 0D':>10s} {'1D':>6s}")
    for ph in PHASES:
        s = [n for n in shots if A[n]["phase"].get(ph) and B[n]["phase"].get(ph)]
        a = lambda k: np.array([A[n]["phase"][ph][k] for n in s])
        b = lambda k: np.array([B[n]["phase"][ph][k] for n in s])
        du, di = b("u_rms_V") - a("u_rms_V"), b("ip_rms_kA") - a("ip_rms_kA")
        lo, hi = boot_ci(du, rng)
        print(f"{ph:7s} {len(s):4d} {np.median(a('dur_ms')):7.1f} | {np.median(a('u_rms_V')):8.2f} {np.median(b('u_rms_V')):6.2f}"
              f" {np.median(du):+7.3f} [{lo:+6.3f},{hi:+6.3f}] {int(np.sum(du > 0)):4d}/{len(s):<3d} {wilcoxon_p(du):6.3f}"
              f" | {np.median(a('u_bias_V')):+9.2f} {np.median(b('u_bias_V')):+6.2f}"
              f" | {np.median(a('ip_rms_kA')):9.2f} {np.median(b('ip_rms_kA')):6.2f} {np.median(di):+7.3f} {int(np.sum(di > 0)):4d}/{len(s):<3d}"
              f" | {np.median(a('ip_bias_kA')):+10.2f} {np.median(b('ip_bias_kA')):+6.2f}")
    # how much of the total U_loop loss each phase carries: SSE difference per phase over the whole set
    print("\nWhere the extra U_loop squared error of 1D sits (sum over shots of 1D - 0D SSE, per phase, share of total):")
    tot = {}
    for ph in PHASES:
        tot[ph] = sum((B[n]["phase"][ph]["u_rms_V"] ** 2 - A[n]["phase"][ph]["u_rms_V"] ** 2) * A[n]["phase"][ph]["n"]
                      for n in shots if A[n]["phase"].get(ph) and B[n]["phase"].get(ph))
    T = sum(tot.values())
    for ph in PHASES:
        print(f"  {ph:6s} {tot[ph] / T:+.2f}")
    # per-shot: which phase decides "1D worse in U_loop"
    worse = [n for n in shots if B[n]["u_rms_V"] > A[n]["u_rms_V"]]
    dom = {}
    for n in worse:
        d = {ph: (B[n]["phase"][ph]["u_rms_V"] ** 2 - A[n]["phase"][ph]["u_rms_V"] ** 2) * A[n]["phase"][ph]["n"]
             for ph in PHASES if A[n]["phase"].get(ph) and B[n]["phase"].get(ph)}
        dom[max(d, key=d.get)] = dom.get(max(d, key=d.get), 0) + 1
    print(f"  shots where 1D U_loop is worse: {len(worse)}/{len(shots)}; phase carrying most of the loss: {dom}")

    print("\nBy time since the measured start (2 ms bins; medians over shots alive in both)")
    print(f"{'t-t0 ms':>8s} {'n':>4s} | {'U bias 0D':>9s} {'1D':>6s} {'U rms 0D':>8s} {'1D':>6s} {'1D worse':>8s} | {'Ip bias 0D':>10s} {'1D':>6s} {'Ip rms 0D':>9s} {'1D':>6s} {'1D worse':>8s}")
    for b in range(N_BINS):
        s = [n for n in shots if A[n]["bins"][b] and B[n]["bins"][b]]
        if len(s) < 8:
            break
        g = lambda R, k: np.array([R[n]["bins"][b][k] for n in s])
        du = g(B, "u_rms_V") - g(A, "u_rms_V")
        di = g(B, "ip_rms_kA") - g(A, "ip_rms_kA")
        print(f"{b * BIN_MS:4.0f}-{(b + 1) * BIN_MS:<3.0f} {len(s):4d} | {np.median(g(A, 'u_bias_V')):+9.2f} {np.median(g(B, 'u_bias_V')):+6.2f}"
              f" {np.median(g(A, 'u_rms_V')):8.2f} {np.median(g(B, 'u_rms_V')):6.2f} {np.mean(du > 0):8.2f}"
              f" | {np.median(g(A, 'ip_bias_kA')):+10.2f} {np.median(g(B, 'ip_bias_kA')):+6.2f} {np.median(g(A, 'ip_rms_kA')):9.2f}"
              f" {np.median(g(B, 'ip_rms_kA')):6.2f} {np.mean(di > 0):8.2f}")

    print("\nBy group (whole window; paired 1D - 0D medians; U_loop worse count)")
    def grp(name, key):
        out = {}
        for n in shots:
            out.setdefault(key(rows[n]), []).append(n)
        print(f"  {name}")
        for k in sorted(out, key=lambda x: (x is None, x)):
            s = out[k]
            du = np.array([B[n]["u_rms_V"] - A[n]["u_rms_V"] for n in s])
            di = np.array([B[n]["ip_rms_kA"] - A[n]["ip_rms_kA"] for n in s])
            ub = np.median([rows[n].get("u_bias_V", np.nan) for n in s])
            print(f"    {str(k):>14s} n {len(s):3d}  dU {np.median(du):+.3f} V (worse {int(np.sum(du > 0))})"
                  f"  dIp {np.median(di):+.3f} kA (worse {int(np.sum(di > 0))})  1D U bias {ub:+.2f} V")
    ub = lambda r: next(f"{lo:g}-{hi:g}" for lo, hi in zip((0, 300, 340, 390, 430, 470), (300, 340, 390, 430, 470, 1e4)) if lo <= r["U_cd"] < hi)
    grp("U_cd [V]", ub)
    grp("pressure [mPa]", lambda r: next(f"{lo:g}-{hi:g}" for lo, hi in zip((0, 9, 11, 13), (9, 11, 13, 1e3)) if lo <= r["p_mpa"] < hi))
    grp("stabilization", lambda r: r["stab"])
    grp("Session", lambda r: r["session"])
    grp("Bt bank U_bt [V]", lambda r: next(f"{lo:g}-{hi:g}" for lo, hi in zip((0, 700, 900), (700, 900, 1e4)) if lo <= r["U_bt"] < hi))


if __name__ == "__main__":
    if "--report" not in sys.argv:
        shots = held_out_shots()
        data = {"shots": shots, "0d": run_model("0d", shots), "1d": run_model("1d", shots)}
        OUT.write_text(json.dumps(data))
        print("wrote", OUT)
    report(json.loads(OUT.read_text()))
