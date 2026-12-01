import json, sys, datetime as dt
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
from calibrate import bd_usable
idx = [e for e in json.load(open("data/conductor_index.json")) if bd_usable(e)]
idx.sort(key=lambda e: e["shot"])
rows = []
prev = {}
for e in idx:
    p = e["parameters"]; wg = p["infrastructure.working_gas"]; tr = p["infrastructure.triggering"]
    nobd = e["b_plasma"] == 0
    short = (not nobd) and (e["t_plasma_duration"] or 0) < 10
    ses = e.get("session_number")
    t = dt.datetime.fromisoformat(e["started_at"]) if e.get("started_at") else None
    pv = prev.get(ses)
    rows.append(dict(shot=e["shot"], ses=ses, p=wg["pressure_mpa"], p_meas=e.get("p_chamber_pressure_predischarge"),
                     ucd=e["U_CD_final"], ubt=e["U_Bt_final"], delay=(tr["ecd_delay_us"] - tr["bt_delay_us"]) / 1e3,
                     nobd=nobd, short=short, fail=nobd or short, probe="probehead" in (e.get("comment") or "").lower(),
                     prev_fail=(pv["fail"] if pv else None), k=(pv["k"] + 1 if pv else 0),
                     gap_min=((t - pv["t"]).total_seconds() / 60 if (pv and t and pv["t"]) else None), t=t))
    prev[ses] = rows[-1]
R = rows
print("usable shots", len(R), "fail", sum(r["fail"] for r in R), "(no breakdown", sum(r["nobd"] for r in R), ", <10 ms", sum(r["short"] for r in R), ")")
def table(key, edges, sel=lambda r: True, label=None):
    print(f"\n{label or key}: bin  n  fail%  nobd%  short%")
    for lo, hi in zip(edges[:-1], edges[1:]):
        g = [r for r in R if sel(r) and r[key] is not None and lo <= r[key] < hi]
        if g:
            n = len(g); print(f"  [{lo:g},{hi:g})  {n:4d}  {100*np.mean([r['fail'] for r in g]):5.1f}  {100*np.mean([r['nobd'] for r in g]):5.1f}  {100*np.mean([r['short'] for r in g]):5.1f}")
table("p", [0, 8, 9, 10, 11, 12, 13, 15, 30], label="requested pressure [mPa]")
table("p_meas", [0, 8, 9, 10, 11, 12, 13, 15, 30], label="measured pre-discharge pressure [mPa]")
table("ucd", [0, 285, 300, 320, 340, 390, 430, 470, 1000], label="U_CD reached [V]")
table("ubt", [0, 600, 700, 760, 800, 900, 2000], label="U_Bt reached [V]")
table("delay", [-10, 0, 0.15, 0.25, 0.5, 1.0, 10], label="E_t delay after Bt trigger [ms]")
table("k", [0, 1, 3, 6, 10, 20, 100], label="shot number within Session")
table("gap_min", [0, 3, 5, 8, 15, 60, 1e5], label="minutes since previous shot of the Session")
print("\nprevious shot of the Session failed:")
for v in (False, True):
    g = [r for r in R if r["prev_fail"] is v]
    print(f"  {v}: n {len(g)} fail {100*np.mean([r['fail'] for r in g]):.1f} % short {100*np.mean([r['short'] for r in g]):.1f} %")
# logistic regression on the burn-through regime (U_cd>=285, p>=9), outcome short|nobd
B = [r for r in R if r["ucd"] >= 285 and r["p"] >= 9 and r["p_meas"] is not None and r["gap_min"] is not None and not r["probe"]]
names = ["const", "p_meas", "ucd/100", "ubt/100", "delay", "prev_fail", "k/10", "log gap"]
X = np.array([[1, r["p_meas"], r["ucd"] / 100, r["ubt"] / 100, r["delay"], float(bool(r["prev_fail"])), r["k"] / 10, np.log(max(r["gap_min"], 0.5))] for r in B])
y = np.array([float(r["fail"]) for r in B])
mu, sd = X[:, 1:].mean(0), X[:, 1:].std(0)
Xs = X.copy(); Xs[:, 1:] = (X[:, 1:] - mu) / sd
nll = lambda b: np.sum(np.logaddexp(0, Xs @ b) - y * (Xs @ b)) + 0.5 * np.sum(b[1:] ** 2) / 10
res = minimize(nll, np.zeros(Xs.shape[1]), method="BFGS")
se = np.sqrt(np.diag(res.hess_inv))
print(f"\nlogistic, burn-through regime (U_cd>=285, p>=9, no probe), n={len(y)}, fail {100*y.mean():.1f} %; standardized coef (per 1 sd)")
for n_, b, s, m, d in zip(names, res.x, se, [0, *mu], [1, *sd]):
    print(f"  {n_:10s} {b:+.2f} +- {s:.2f}   (z {b/s:+.1f})  mean {m:.2f} sd {d:.2f}")
# per Session
print("\nper Session: n, fail%, median p_meas, median gap, first shot date")
by = {}
for r in R: by.setdefault(r["ses"], []).append(r)
for k in sorted(by, key=str):
    g = by[k]
    if len(g) >= 5:
        print(f"  {k}: {len(g):3d} {100*np.mean([r['fail'] for r in g]):5.1f}  p {np.median([r['p_meas'] or np.nan for r in g]):5.1f}  gap {np.nanmedian([r['gap_min'] if r['gap_min'] is not None else np.nan for r in g]):5.1f}  {g[0]['t'].date() if g[0]['t'] else ''}")
