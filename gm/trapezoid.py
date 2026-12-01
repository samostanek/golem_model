"""A trapezoidal plasma current: target, metrics, and a feed-forward fitted on the model.

Target: Ip = 0 until t0 (breakdown), a straight ramp to I at tr, flat to tf, a straight
ramp to 0 at te. Times in ms on the DAS axis (t = 0 is the trigger, as for the FPGA).

The FPGA setpoint (FPGA_waveform) is the trapezoid in Rogowski counts. The feed-forward
(waveform_FF) is fitted here so that the nominal model follows the trapezoid: scipy
least_squares on the breakpoint values, the PID included, bounded below DAC full scale.
"""
from dataclasses import replace

import numpy as np
from scipy.optimize import least_squares

from .commandline import parse
from .params import default_params
from .simulate import run

from .fpga import AMPS_PER_COUNT as A_PER_COUNT   # Rogowski counts -> A of Ip + Ich, measured (gm/fpga.py)
H = 25e-6

BASE = ("--infrastructure.bt_ecd \"U_Bt={U_Bt},t_Bt={t_Bt},U_cd={U_cd},t_cd={t_cd},O_Bt='CW',O_cd='CW'\" "
        "--infrastructure.workinggas \"S_mode='p_wg',S_gas='H',p_H={p},U_v=0\"")


def target_pts(tgt):
    I, t0, tr, tf, te = tgt
    return [(0.0, 0.0), (t0, 0.0), (tr, I), (tf, I), (te, 0.0)]


def target_at(tgt, t_ms):
    T, V = zip(*target_pts(tgt))
    y = np.interp(t_ms, T, V)
    return np.where(np.asarray(t_ms) > T[-1], 0.0, y)


def setpoint_string(tgt, tail_ms, ich=None):
    """The trapezoid as FPGA_waveform, in Rogowski counts. The SignalLab's reconstruction is Ip + the chamber
    current (gm/fpga.py sees_chamber, AMPS_PER_COUNT), so with ich = (t [ms], I_ch [A]), the chamber current of a
    reference run, the setpoint is Ip_target + I_ch at its breakpoints (from the bank's trigger at 1.2 ms to the end of
    the ramp down, 14 breakpoints). Without it the PID sees 0.5-0.8 kA above a zero setpoint before breakdown and
    brakes."""
    if ich is None:
        pts = [(t, round(v / A_PER_COUNT)) for t, v in target_pts(tgt)]
        if pts[-1][0] < tail_ms:
            pts.append((tail_ms, 0))
        return ";".join(f"{t:g},{v}" for t, v in pts)
    I, t0, tr, tf, te = tgt
    t_ich, a_ich = (np.asarray(x, float) for x in ich)
    knots = sorted({0.0, 1.2, 2.0, 3.0, t0, t0 + 1.5, (t0 + tr) / 2, tr, (tr + tf) / 2, tf, (tf + te) / 2, te,
                    te + 2.0, float(tail_ms)})
    knots = [k for k in knots if k <= tail_ms]
    vals = [float(target_at(tgt, k)) + (float(np.interp(k, t_ich, a_ich)) if 1.2 <= k <= te else 0.0) for k in knots]
    return ";".join(f"{k:g},{round(v / A_PER_COUNT)}" for k, v in zip(knots, vals))


def pwl_string(knots, vals):
    return ";".join(f"{k:g},{int(round(v))}" for k, v in zip(knots, vals))


def pid_group(sp, kp=0, ki=0, kd=0, ff="", version="1.3.0"):
    ffp = f",waveform_FF='{ff}'" if ff else ""
    return (f"--infrastructure.currentstabilization \"main_switch='off',FPGA_waveform='{sp}'{ffp},"
            f"PID_Kp={kp},PID_Ki={ki},PID_Kd={kd},FPGA_bitstream_version='{version}'\"")


def pos_group(radial, vertical):
    return (f"--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',radial_waveform='{radial}',"
            f"vertical_switch='on',vertical_waveform='{vertical}'\"")


def command(U_Bt=775, U_cd=320, t_Bt=1000, t_cd=1200, p=12, parts=()):
    return "./Dirigent.sh --discharge " + " ".join(
        [BASE.format(U_Bt=U_Bt, U_cd=U_cd, t_Bt=t_Bt, t_cd=t_cd, p=p), *parts])


def simulate(cmd, record_ms=80, P=None, overrides=None, h=H, pid_extra=None):
    """pid_extra: PidConfig fields that no command line carries (e.g. the ki_scale what-if)."""
    sc = replace(parse(cmd, **(pid_extra or {})), record_ms=record_ms)
    return sc, run(sc, P or default_params(), h=h, overrides=overrides)


def metrics(r, tgt):
    """How close Ip comes to the trapezoid. Percentages are of the flat-top level I."""
    I, t0, tr, tf, te = tgt
    t = r.t * 1e3
    ip = r.traces["Ip"]
    out = {"duration_ms": round(r.duration_ms, 2), "end": r.end_reason}
    if r.t_start is None:
        out["ok"] = False
        return out
    tend = (r.t_end if r.t_end is not None else r.t[-1]) * 1e3
    k = (t >= tr + 1.0) & (t <= tf) & (t <= tend)
    if k.sum() < 10:
        out["ok"] = False
        return out
    f = ip[k]
    out["flat_mean_kA"] = round(float(f.mean()) / 1e3, 3)
    out["flat_pp_pct"] = round(float(100 * (f.max() - f.min()) / I), 2)
    out["flat_rms_pct"] = round(float(100 * np.sqrt(np.mean((f - I) ** 2)) / I), 2)
    out["flat_offset_pct"] = round(float(100 * (f.mean() - I) / I), 2)
    # straightness, whatever the level: rms about the flat top's own mean, and its drift end to end (linear fit)
    out["flat_dev_pct"] = round(float(100 * np.std(f) / I), 2)
    tf_ = t[k]
    out["flat_tilt_pct"] = round(float(100 * np.polyfit(tf_, f, 1)[0] * (tf_[-1] - tf_[0]) / I), 2)
    k = (t >= t0) & (t <= tr + 0.5) & (ip > 0.1 * I) & (ip < 0.9 * I)
    if k.sum() > 10:
        c = np.polyfit(t[k], ip[k], 1)
        out["up_rate_kA_ms"] = round(float(c[0]) / 1e3, 3)
        out["up_lin_rms_pct"] = round(float(100 * np.sqrt(np.mean((ip[k] - np.polyval(c, t[k])) ** 2)) / I), 2)
    k = (t >= tf) & (t <= tend) & (ip > 0.1 * I) & (ip < 0.9 * I)
    if k.sum() > 10:
        c = np.polyfit(t[k], ip[k], 1)
        out["down_rate_kA_ms"] = round(float(c[0]) / 1e3, 3)
        out["down_lin_rms_pct"] = round(float(100 * np.sqrt(np.mean((ip[k] - np.polyval(c, t[k])) ** 2)) / I), 2)
    k = (t >= tend - 0.5) & (t <= tend)
    out["Ip_at_end_kA"] = round(float(ip[k].max()) / 1e3, 2) if k.any() else None
    below = np.nonzero((t >= tf) & (ip < 0.1 * I))[0]
    t10 = float(t[below[0]]) if len(below) else tend
    out["t_below10_ms"] = round(t10, 1)
    out["overrun_ms"] = round(max(0.0, t10 - te), 1)
    k = (t >= t0) & (t <= min(te, tend))
    out["rms_pct"] = round(float(100 * np.sqrt(np.mean((ip[k] - target_at(tgt, t[k])) ** 2)) / I), 2)
    s = r.summary
    out.update(ok=True, q_min=s.get("q_min"), Ia_max_A=s.get("Ia_max_A"), dac_saturated_ms=s.get("dac_saturated_ms"),
               k1_overflow=s.get("k1_overflow"), U_loop_mean_V=s.get("U_loop_mean_V"), phi_end_Vs=s.get("phi_end_Vs"))
    return out


def fit_trapezoid(t_ms, ip_A, t_end_ms):
    """Best trapezoid through a measured or simulated Ip: (I, t0, tr, tf, te) and rms in % of I."""
    from scipy.optimize import minimize
    k = t_ms <= t_end_ms + 0.3
    t, y = t_ms[k], ip_A[k]
    t0 = float(t[np.argmax(y > 200)]) - 0.3
    k = t >= t0
    t, y = t[k], y[k]

    def f(p):
        I, tr, tf, te = p
        if not (t0 < tr < tf <= te <= t_end_ms + 2):
            return 1e9
        return float(np.sqrt(np.mean((y - np.interp(t, [t0, tr, tf, te], [0, I, I, 0], right=0)) ** 2)))

    best = None
    for tr in (15, 20, 25):
        for tf in (35, 45, t_end_ms - 8):
            x0 = [np.percentile(y, 95), tr, max(tf, tr + 2), t_end_ms]
            res = minimize(f, x0, method="Nelder-Mead", options={"xatol": 0.05, "fatol": 1, "maxiter": 2000})
            if best is None or res.fun < best.fun:
                best = res
    I, tr, tf, te = best.x
    return {"I": float(I), "t0": float(t0), "tr": float(tr), "tf": float(tf), "te": float(te),
            "rms_pct": float(100 * best.fun / I)}


def _ip_on(a):
    """Worker: Ip of one command interpolated on tt (module level, so a multiprocessing Pool can run it)."""
    cmd, record_ms, P, overrides, tt, *rest = a
    _, r = simulate(cmd, record_ms, P, overrides, pid_extra=rest[0] if rest else None)
    return np.interp(tt, r.t * 1e3, r.traces["Ip"])


def fit_feed_forward(tgt, knots, banks=None, version="1.3.0", kp=0, ki=0, limit=7600, overrides=None, record_ms=80,
                     t_quiet=3.6, pos=None, x0=None, max_nfev=40, w_flat=2.0, smooth=0.05, P=None, pinned=None,
                     pool=None, ich=None, pid_extra=None, robust=None, w_robust=1.0):
    """Breakpoint values of waveform_FF (counts) at the given knot times, fitted so the nominal Ip
    follows the trapezoid. Knots up to t_quiet stay at 0 (nothing before breakdown); `pinned`
    {knot index: value} fixes others (e.g. 0 at the window's end). `pool`: a multiprocessing Pool that
    computes the finite-difference columns of the Jacobian in parallel (same result as without).
    `robust`: a list of plasma changes (override dicts, on top of `overrides`) whose flat tops are also fitted,
    each on its own straightness (Ip about its own flat-top mean, weight w_robust x w_flat), not on the level:
    a feed-forward that leaves the PID the range those plasmas need."""
    banks = banks or {}
    I, t0, tr, tf, te = tgt
    fixed = {j: 0.0 for j, k in enumerate(knots) if k <= t_quiet}
    fixed.update(pinned or {})
    free = [j for j in range(len(knots)) if j not in fixed]
    tt = np.arange(t0 + 0.5, min(te + 5, record_ms - 1), 0.25)
    tg = target_at(tgt, tt)
    w = np.where((tt >= tr) & (tt <= tf), w_flat, np.where(tt > te, 0.5, 1.0))
    sp = setpoint_string(tgt, knots[-1], ich)

    def build(x):
        vals = np.zeros(len(knots))
        for j, v in fixed.items():
            vals[j] = v
        vals[free] = np.asarray(x) * 1000
        parts = [pid_group(sp, kp, ki, ff=pwl_string(knots, vals) if np.any(np.abs(vals) > 0.5) else "",
                           version=version)]
        if pos:
            parts.append(pos_group(*pos))
        return command(parts=parts, **banks), vals

    P = P or default_params()
    last = {}                                   # least_squares asks for resid(x) and then jac(x) at the same x

    variants = [overrides] + [{**(overrides or {}), **v} for v in (robust or [])]
    kflat = (tt >= tr) & (tt <= tf)

    def from_ips(x, ips):
        parts = [w * (ips[0] - tg) / I, smooth * np.diff(x, 2)]
        for ip in ips[1:]:
            f = ip[kflat]
            parts.append(w_robust * w_flat * (f - f.mean()) / I)
        return np.concatenate(parts)

    def run_all(cmds):
        jobs = [(c, record_ms, P, ov, tt, pid_extra) for c in cmds for ov in variants]
        out = list(pool.map(_ip_on, jobs) if pool is not None else map(_ip_on, jobs))
        nv = len(variants)
        return [out[i * nv:(i + 1) * nv] for i in range(len(cmds))]

    def resid(x):
        key = np.asarray(x, float).tobytes()
        if key not in last:
            last.clear()
            last[key] = from_ips(x, run_all([build(x)[0]])[0])
        return last[key]

    lo, hi = -limit / 1000, limit / 1000

    def jac(x):
        f0 = resid(x)
        xs, steps = [], []
        for j in range(len(x)):
            step = 0.12 if x[j] + 0.12 <= hi else -0.12
            x1 = np.array(x, float)
            x1[j] += step
            xs.append(x1); steps.append(step)
        ips = run_all([build(x1)[0] for x1 in xs])
        J = np.zeros((len(f0), len(x)))
        for j, (x1, ip) in enumerate(zip(xs, ips)):
            J[:, j] = (from_ips(x1, ip) - f0) / steps[j]
        return J

    x0 = np.zeros(len(free)) if x0 is None else np.clip(x0, lo, hi)
    sol = least_squares(resid, x0, jac=jac, bounds=(lo, hi), max_nfev=max_nfev)
    cmd, vals = build(sol.x)
    _, r = simulate(cmd, record_ms, P, overrides, pid_extra=pid_extra)
    return {"command": cmd, "result": r, "knots": list(knots), "ff_values": [int(round(v)) for v in vals],
            "ff": pwl_string(knots, vals), "setpoint": sp, "metrics": metrics(r, tgt), "cost": float(sol.cost)}
