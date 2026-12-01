"""Calibrate the model against the cached shots and write gm/fitted.json.

Stages (run all, or name some):  python calibrate.py [tf] [circuit] [aux] [density] [plasma] [wall] [runaway] [position]
                                                    [camera] [scatter] [termination] [joint] [breakdown]
  tf        RLC + crowbar of the Bt bank            <- Bt of 8 shots
  circuit   bank, primary, leakage, core curve      <- U_loop with the MEASURED Ip imposed
  aux       AE Techron gain and coupling            <- DAC A vs AE Techron scope (54969-54984), U_loop replay
  density   particle balance (fuel, tau_p, recycling, wall release) and one wall inventory per Session
            <- interferometry of every cached plasma shot (round 3; before: fuel fraction, report only)
  plasma    confinement tau_E(n, q), impurities, avalanche, l_i(t)  <- Ip, U_loop, plasma start (one confinement
            factor per Session with the particle balance on, else per shot); covariance in the report
  wall      per-shot confinement factors of every cached plasma shot, split into Session and within-Session spread
  runaway   Dreicer multiplier of the runaway beam (report only)  <- Ip tail 1-3 ms after the thermal quench
  position  shift response, iron share kept saturated  <- end times: shots without position control, #55094, #54785,
            #55039 (flux quench off)
  camera    stray B_r, vertical coil gain           <- fast-camera vertical centroid of up to 40 shots (relative)
  scatter   f_imp spread, random-disruption rate    <- the 14 repeats #55105-#55118 (durations, failures, Ip band)
  termination  quench flux as the core saturates  <- end times and Ip before the end of #55105-#55118
  joint     position + scatter + termination constants together (round 3; replaces running the three grids)
  breakdown failure fraction vs U_cd and pressure (report only)  <- every usable Conductor-era shot
  plasma1d  the 1D plasma (gm/plasma1d.py): C_tau, q_exp, f_imp, chi_shape  <- Ip, U_loop of PLASMA_SHOTS;
            writes gm/fitted_1d.json, not gm/fitted.json (round 4). Not part of a plain run: name it
Each stage starts from the values the earlier stages wrote.
"""
import json
import os
import re
import sys
import time
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares, minimize_scalar

from gm.circuit import Transformer, toroidal_field
from gm.montecarlo import run_many, stats
from gm.params import FITTED, FITTED_1D, MU0, Params, values_1d
from gm.shots import load
from gm.simulate import Scenario, run

H = 25e-6


def current_values():
    return json.loads(FITTED.read_text())["values"] if FITTED.exists() else {}


def save(values, report):
    data = json.loads(FITTED.read_text()) if FITTED.exists() else {"values": {}, "report": {}}
    data["values"].update({k: float(v) for k, v in values.items()})
    data["report"].update(report)
    data["updated"] = time.strftime("%Y-%m-%d %H:%M")
    FITTED.write_text(json.dumps(data, indent=1))


def model_1d():
    """True when GM_PLASMA_MODEL=1: params() returns the 1D plasma and stages joint/plasma1d write gm/fitted_1d.json."""
    return os.environ.get("GM_PLASMA_MODEL") == "1"


def save_1d(values, report):
    """Merge into gm/fitted_1d.json (the 1D overlay); gm/fitted.json is not touched."""
    data = json.loads(FITTED_1D.read_text()) if FITTED_1D.exists() else {"values": {}, "report": {}}
    data["values"].update({k: float(v) for k, v in values.items()})
    data["report"].update(report)
    data["updated"] = time.strftime("%Y-%m-%d %H:%M")
    data["note"] = "1D plasma constants (stages plasma1d and joint with GM_PLASMA_MODEL=1); on top of gm/fitted.json"
    FITTED_1D.write_text(json.dumps(data, indent=1))


def params():
    """The fitted constants; with GM_PLASMA_MODEL=1 in the environment, the 1D plasma and gm/fitted_1d.json on top."""
    v = current_values()
    if model_1d():
        v.update(values_1d())
    return Params().updated(**v)


def params_0d():
    """The 0D model's constants (gm/fitted.json only), whatever GM_PLASMA_MODEL says."""
    return Params().updated(**current_values())


def pid_of(shot):
    """The real_time_pid settings of a shot. No FPGA_bitstream_version recorded = the 1.0.0 behaviour
    (PID output straight to DAC A), which is what the DAC A records of 54969-54983 show."""
    from gm.commandline import has_output_integrator, window_for
    from gm.fpga import PidConfig
    p = shot.params.get("infrastructure.real_time_pid")
    if not p or not p.get("FPGA_waveform"):
        return None
    version = p.get("FPGA_bitstream_version") or "1.0.0"
    return PidConfig(setpoint=p["FPGA_waveform"], feed_forward=p.get("waveform_FF") or "",
                     Kp=int(p.get("PID_Kp") or 0), Ki=int(p.get("PID_Ki") or 0), Kd=int(p.get("PID_Kd") or 0),
                     window_s=window_for(version), output_integrator=has_output_integrator(version))


def scenario_of(shot, **kw):
    p = shot.params
    pos = p.get("infrastructure.position_stabilization") or {}
    cs = p.get("infrastructure.current_stabilization") or {}
    on = pos.get("main_switch") == "on"
    return Scenario(U_bt=shot.U_bt, U_cd=shot.U_cd, bank_reach=1.0,
                    t_bt_us=shot.t_bt * 1e6, t_cd_us=shot.t_cd * 1e6, pressure_mpa=shot.pressure_mpa or 12.0,
                    radial_waveform=pos.get("radial_waveform", "") if on and pos.get("radial_switch") == "on" else "",
                    vertical_waveform=pos.get("vertical_waveform", "") if on and pos.get("vertical_switch") == "on" else "",
                    cs_waveform=cs.get("waveform", "") if cs.get("main_switch") == "on" else "",
                    pid=pid_of(shot),
                    **{"record_ms": max(40.0, (shot.t_end or 0.04) * 1e3 + 3), "name": str(shot.number), **kw})


def as_run(s, sc):
    """The scenario of what ran, where the discharge comment says it differs from the request: "Techrons-OFF"
    (#55158-#55176) switched the stabilization amplifiers off although the request has the waveforms on.
    Returns (scenario, note or None)."""
    if "techrons-off" in (s.meta.get("comment") or "").lower():
        return replace(sc, cs_waveform="", radial_waveform="", vertical_waveform="", pid=None), "stabilization off (comment)"
    return sc, None


@lru_cache(maxsize=1)
def session_map():
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    return {e["shot"]: e.get("session_number") for e in idx}


# Shots with a probe inside the chamber (2026-12-01: excluded from every fit until the model has a probe; IMPROVEMENTS
# item 18). From the discharge comments: the double ball-pen probe of Sessions 4783-4784 (#54814-#54822, tip at
# r = 70-100 mm) and the EMTRAIC probe heads of Sessions 4814-4815 (#55137-#55176, r = 67-80 mm), both at or inside
# the 85 mm limiter. Detectors outside the vessel ("scintillation probes", #55104) do not count. session_rank still
# counts these shots: they condition the wall like any other.
PROBE_RE = re.compile(r"ball.?pen|langmuir|probe.?head|\bBPP|\bLP[_-]", re.I)


@lru_cache(maxsize=1)
def probe_shots():
    """Shot numbers whose discharge comment says a probe was in the chamber (PROBE_RE), from data/conductor_index.json."""
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    return frozenset(e["shot"] for e in idx if PROBE_RE.search(e.get("comment") or ""))


@lru_cache(maxsize=1)
def session_rank():
    """{shot: k}, k = 1 for the first shot of its Session, counted over the usable shots (bd_usable) in shot order, as in
    docs/research/golem-failure-statistics.md; shots outside that set get the rank of the next usable one."""
    idx = sorted(json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text()), key=lambda e: e["shot"])
    cnt, out = {}, {}
    for e in idx:
        ses = e.get("session_number")
        k = cnt.get(ses, 0) + 1
        out[e["shot"]] = k
        if bd_usable(e):
            cnt[ses] = k
    return out


def first_shot_factor(P, n):
    """Wall gas of shot n relative to its Session's conditioned value (round 5, stage wallgas)."""
    pl = P.plasma
    if pl.inv_first == 1.0:
        return 1.0
    k = session_rank().get(n, 99)
    return 1.0 + (pl.inv_first - 1.0) * float(np.exp(-(k - 1) / max(pl.inv_kc, 1e-3)))


_INV = {}


def _session_report():
    mt = (FITTED.stat().st_mtime if FITTED.exists() else None,
          FITTED_1D.stat().st_mtime if (model_1d() and FITTED_1D.exists()) else None)
    if _INV.get("mtime") != mt:
        rep = json.loads(FITTED.read_text())["report"] if FITTED.exists() else {}
        _INV["mtime"] = mt
        _INV["inv"] = {int(k): v for k, v in (((rep.get("density") or {}).get("session_wall_inventory_1e18")) or {}).items()}
        _INV["conf"] = {int(k): v for k, v in (((rep.get("plasma") or {}).get("log_C_tau_by_session")) or {}).items()}
        _INV["imp"] = {int(k): v for k, v in (((rep.get("joint") or {}).get("session_log_f_imp")) or {}).items()}
        _INV["haz"] = {int(k): v for k, v in (((rep.get("joint") or {}).get("session_log_hazard_startup")) or {}).items()}
        if mt[1] is not None:                         # 1D: the Session f_imp factors of the 1D joint fit, when it has run
            imp = ((json.loads(FITTED_1D.read_text())["report"].get("joint") or {}).get("session_log_f_imp"))
            _INV["imp"] = {int(k): v for k, v in (imp or {}).items()}     # none: not the 0D ones (round 5)
            _INV["haz"] = {}                                                # 0D only (hazard_startup is off in 1D)
            wg = ((json.loads(FITTED_1D.read_text())["report"].get("wallgas") or {}).get("session_log_wallgas"))
            _INV["wallgas"] = {int(k): v for k, v in (wg or {}).items()}
            s1 = json.loads(FITTED_1D.read_text())["report"].get("session1d") or {}
            if s1.get("session_wall_inventory_1e18"):  # stage session1d (step 1, 2026-12-01): the Sessions fitted in 1D
                _INV["inv"] = {int(k): v for k, v in s1["session_wall_inventory_1e18"].items()}
            if s1.get("log_C_tau_by_session"):
                _INV["conf"] = {int(k): v for k, v in s1["log_C_tau_by_session"].items()}
    return _INV


def session_inventory():
    """{Session: wall_inventory [1e18 m^-3]} from stage density (re-read when gm/fitted.json changes)."""
    return _session_report()["inv"]


def session_confinement():
    """{Session: log confinement factor} from stage plasma (Sessions in its shot set)."""
    return _session_report()["conf"]


def session_impurity():
    """{Session: log f_imp factor} from stage joint's failure term (round 3b), relative to the reference Session."""
    return _session_report().get("imp") or {}


def session_hazard():
    """{Session: log factor on hazard_startup} from stage joint's failure term (0D, since 2026-12-02)."""
    return _session_report().get("haz") or {}


def shot_params(P, n, confinement=True, impurity=True, wallgas=True, hazard=True):
    """P for shot n with what is known of its Session, when the particle balance is on (else P): the wall inventory
    fitted to the Session's interferometry (stage density); with confinement=True the Session's confinement factor
    fitted to its Ip and U_loop (stage plasma); with impurity=True its f_imp factor fitted to its failure count (stage
    joint). Stages plasma and wall fit the confinement factor themselves (confinement=False), stage joint the impurity
    factor (impurity=False). A Session without them keeps P's values (the median inventory, factors 1)."""
    if P.plasma.dens_model != 1:
        return P
    k = session_map().get(n)
    kw = {}
    q = session_inventory().get(k)
    if q is not None:
        kw["wall_inventory"] = q
    zg = _session_report().get("wallgas", {}).get(k) if (wallgas and q is None) else None
    if zg is not None:                                 # stage wallgas's factor for a Session stage density lacks (1D)
        kw["wall_inventory"] = P.plasma.wall_inventory * float(np.exp(zg))
    g = first_shot_factor(P, n)
    if g != 1.0:
        kw["wall_inventory"] = kw.get("wall_inventory", P.plasma.wall_inventory) * g
    z = session_confinement().get(k) if confinement else None
    if z is not None:
        kw["C_tau"] = P.plasma.C_tau * float(np.exp(z))
    w = session_impurity().get(k) if impurity else None
    if w is not None:
        kw["f_imp"] = P.plasma.f_imp * float(np.exp(w))
    wh = session_hazard().get(k) if hazard else None
    if wh is not None:                                 # 0D since 2026-12-02: the Session's factor on the ramp-up hazard
        kw["hazard_startup"] = P.plasma.hazard_startup * float(np.exp(wh))
    return P.updated(**kw) if kw else P


def session_known(n):
    """True when stage density or stage plasma has a value for shot n's Session."""
    k = session_map().get(n)
    return k in session_inventory() or k in session_confinement()


# ---------------------------------------------------------------- tf
def stage_tf():
    shots = [load(n) for n in (55094, 55118, 54785, 55039, 54741, 55009, 55074, 54734)]
    P = params()

    def res(x):
        m = replace(P.machine, L_bt=x[0], R_bt=x[1], k_bt=x[2])
        out = []
        for s in shots:
            t, b = s.signal("Bt")
            t, b = t[::50], b[::50]
            out.append(toroidal_field(t, s.U_bt, s.t_bt, m) - b)
        return np.concatenate(out)

    r = least_squares(res, [2.5e-3, 0.057, 0.097], x_scale=[1e-3, 0.01, 0.01])
    rms = float(np.sqrt(np.mean(r.fun ** 2)))
    save({"L_bt": r.x[0], "R_bt": r.x[1], "k_bt": r.x[2]}, {"tf_rms_T": rms})
    print("tf", r.x, "rms", rms)


# ---------------------------------------------------------------- circuit
# Plasma shots replayed with the measured Ip imposed. Until 2026-11-30 the set was the first seven
# and the AE Techron winding was left open in the replay, although #55094 ran the open-loop waveform
# (about 147 A from 18 to 55 ms). Since then: the AE Techron current is imposed (aux_current_of), the
# long open-loop shots #55118, #55105, #55075 weigh in the late phase, the real_time_pid shots with
# the AE Techron scope (54969-54984) are added, and N_aux is fitted together with the core.
CIRCUIT_SHOTS = (55074, 55039, 55064, 55094, 54785, 55108, 55050, 55118, 55105, 55075)
CIRCUIT_SCOPE_SHOTS = (54969, 54970, 54971, 54972, 54975, 54976, 54978, 54981, 54983, 54984)
CIRCUIT_NAMES = ["N1", "R1", "L_sigma", "phi_s", "phi_k", "Lam_air", "Lam0", "N_aux", "awg_volts_per_unit", "awg_tau"]
PHI0_SIGMA = 0.02           # V s, prior width of the per-shot remanent flux (a nuisance parameter)
# Held, not fitted: the plasma shots barely see the low-flux permeance (the magnetizing current is small next
# to Ip), and freed it ran to Lam0 = 2.8e-3, phi_s = 0.069 V s, which contradicts the measured magnetization
# curve of vacuum shot #26768 (2018 fit, phi_s = 0.126 V s; KB transformer-and-current-drive.md section 4) and
# drives the pre-biased core of build_phase6.py deep into saturation.
CIRCUIT_HELD = {"phi_s": 0.125, "Lam0": 7.23e-5}
CIRCUIT_PICKUP = 0          # round 5: 1 would fit the U_loop of a pickup at b_loop (pickup_correction). Tested and rejected
                            # (README round 5): in the fastest Ip fall of each of the 20 circuit shots the measured U_loop
                            # (2-46 V) equals the replay's d(phi)/dt within 0.1-4 V, where the correction is -5 to -31 V.
                            # So GOLEM's U_loop is the core drive d(phi)/dt; stage circuit stays as it was


def aux_current_of(P, s):
    """The AE Techron current of a shot as (t [s], I [A]), or None when its winding carried none:
    the scope record for 54969-54984, else the open-loop waveform x awg_volts_per_unit x gain."""
    rec = scope_record(s.number)
    if rec is not None:
        t, v, I = rec
        Iu = np.where(np.abs(I) >= SCOPE_CLIP_A, P.machine.amp_gain_A_per_V * v, I)   # clipped: DAC x gain
        Is = np.convolve(Iu, np.ones(1000) / 1000, mode="same")                      # 0.5 ms: scope steps
        return t[::50], Is[::50]
    wf = s.waveform("infrastructure.current_stabilization", "waveform")
    if wf and P.machine.awg_amp_powered:
        from gm.simulate import parse_awg, awg_value
        pts = parse_awg(wf)
        m = P.machine
        t = np.arange(0, 0.1, 1e-4)
        I = np.array([m.amp_gain_A_per_V * m.awg_volts_per_unit * awg_value(pts, x) for x in t])
        if m.awg_tau > 0:                                   # the same first-order lag as gm/simulate.run
            for i in range(1, len(I)):
                I[i] = I[i - 1] + (I[i] - I[i - 1]) * min(1.0, 1e-4 / m.awg_tau)
        return t, I
    return None


def replay(P, s, tmax, aux=None):
    """Transformer driven by the bank, with the measured Ip imposed and, when given, the measured or
    commanded AE Techron current (aux = (t, I)). Returns t, U_loop."""
    tr = Transformer(P.machine, s.U_cd)
    ip = s.signal("Ip")
    ts = np.arange(0, tmax, H)
    out = np.zeros_like(ts)
    Ia = np.interp(ts, aux[0], aux[1], left=0, right=0) if aux is not None else None
    for i, t in enumerate(ts):
        if t >= s.t_cd:
            tr.fire()
        I = np.interp(t, ip[0], ip[1], left=0, right=ip[1][-1]) if ip else 0.0
        out[i] = tr.step(H, "prescribed" if ip else "none", Ip_set=max(I, 0.0),
                         aux_active=Ia is not None, I_aux_cmd=float(Ia[i]) if Ia is not None else 0.0)
    return ts, out


def pickup_correction(P, s, ts):
    """mu0 R0 (ln(8 R0 / b_loop) - 2) dIp/dt of the measured Ip on ts (0.25 ms boxcar against the digitizer noise):
    the external flux change the U_loop pickup does not link (docs/research/design-takeaways.md sec. 2)."""
    ip = s.signal("Ip")
    if not ip:
        return 0.0
    m, pl = P.machine, P.plasma
    I = np.interp(ts, ip[0], np.maximum(ip[1], 0.0), left=0, right=max(ip[1][-1], 0.0))
    w = max(int(round(0.25e-3 / (ts[1] - ts[0]))), 1)
    I = np.convolve(I, np.ones(w) / w, mode="same")
    return MU0 * m.R0 * (np.log(8 * m.R0 / pl.b_loop) - 2) * np.gradient(I, ts)


def _circuit_one(args):
    """One shot's U_loop misfit (top level, so a process pool can run it)."""
    P, n, phi0 = args
    s = load(n)
    Pa = P.updated(amp_v_max=1e6, amp_i_max=1e4, amp_tau=1e-6)     # the imposed current is what flowed
    if phi0 is not None:
        Pa = Pa.updated(phi0=float(phi0))
    tu, u = s.signal("U_loop")
    ts, out = replay(Pa, s, s.t_end - 0.7e-3, aux_current_of(P, s))
    if P.plasma.loop_pickup:                       # round 5: compare what the pickup loop sees (gm/simulate.run)
        out = out - pickup_correction(P, s, ts)
    k = ts > s.t_cd + 0.2e-3
    e = out[k] - np.interp(ts[k], tu, u)
    late = ts[k] > 0.040
    row = {"rms_V": round(float(np.sqrt(np.mean(e ** 2))), 3),
           "late_rms_V": round(float(np.sqrt(np.mean(e[late] ** 2))), 3) if late.any() else None}
    return e[::8] / np.sqrt(k.sum() / 8), row


def circuit_residual(P, shots, phi0=None, detail=False, pool=None):
    """U_loop misfit per shot, each shot weighted by its own mean square. phi0: per-shot remanent flux."""
    jobs = [(P, s.number, None if phi0 is None else float(phi0[j])) for j, s in enumerate(shots)]
    out = pool.map(_circuit_one, jobs) if pool is not None else [_circuit_one(a) for a in jobs]
    if detail:
        return {s.number: row for s, (_, row) in zip(shots, out)}
    return np.concatenate([r for r, _ in out])


def vacuum_check(P, n=55009, tmax=0.040):
    """Vacuum shot #55009 (not in the fit): U_loop rms over the record, plateau and collapse."""
    s = load(n)
    tu, u = s.signal("U_loop")
    ts, out = replay(P, s, tmax)
    k = ts > s.t_cd + 0.2e-3
    e = out[k] - np.interp(ts[k], tu, u)
    um = np.interp(ts, tu, u)
    return {"rms_V": round(float(np.sqrt(np.mean(e ** 2))), 3),
            "U_at_8ms_model_meas": [round(float(np.interp(8e-3, ts, out)), 2), round(float(np.interp(8e-3, ts, um)), 2)],
            "U_at_20ms_model_meas": [round(float(np.interp(20e-3, ts, out)), 2), round(float(np.interp(20e-3, ts, um)), 2)],
            "flux_40ms_model_meas": [round(float(np.sum(out) * H), 4), round(float(np.sum(um) * H), 4)]}


def stage_circuit(x0=None, with_phi0=True):
    """Core, primary and N_aux jointly; one remanent flux per shot as a nuisance with a 0.02 V s prior."""
    shots = [load(n) for n in CIRCUIT_SHOTS + CIRCUIT_SCOPE_SHOTS]
    P0 = params().updated(**CIRCUIT_HELD, loop_pickup=CIRCUIT_PICKUP)
    names = [k for k in CIRCUIT_NAMES if k not in CIRCUIT_HELD]
    free = [CIRCUIT_NAMES.index(k) for k in names]
    x0 = list(x0 or [getattr(P0.machine, k) for k in names])
    nc, ns = len(names), len(shots)

    def split(x):
        return P0.updated(**dict(zip(names, x[:nc]))), (np.asarray(x[nc:]) if with_phi0 else None)

    from multiprocessing import Pool
    pool = Pool(8)

    def res(x):
        P, phi0 = split(x)
        r = circuit_residual(P, shots, phi0, pool=pool)
        return np.concatenate([r, phi0 / PHI0_SIGMA * 0.05]) if with_phi0 else r

    xs = [[5, 0.2, 0.01, 0.02, 2, 1e-6, 1e-4, 2, 0.02, 1e-3][i] for i in free]
    lo = [[15, 0, 0, 0.03, 2, 0, 1e-6, -40, 0.05, 0.0][i] for i in free]
    hi = [[70, 3, 0.2, 0.3, 30, 2e-5, 5e-3, 10, 0.6, 0.02][i] for i in free]
    if with_phi0:
        x0 += [0.0] * ns; xs += [0.01] * ns; lo += [-0.1] * ns; hi += [0.1] * ns
    # each phi0 moves only its own shot's residual: lets least_squares group those columns
    m = len(res(x0))
    sp = None
    if with_phi0:
        from scipy.sparse import lil_matrix
        sp = lil_matrix((m, nc + ns), dtype=int)
        sp[:, :nc] = 1
        P, _ = split(x0)
        sizes = [len(circuit_residual(P, [s])) for s in shots]
        i0 = 0
        for j, n in enumerate(sizes):
            sp[i0:i0 + n, nc + j] = 1; sp[m - ns + j, nc + j] = 1; i0 += n
    r = least_squares(res, x0, x_scale=xs, bounds=(lo, hi), max_nfev=60, jac_sparsity=sp, method="trf")
    P, phi0 = split(r.x)
    nfit = m - (ns if with_phi0 else 0)
    rms = float(np.sqrt(np.mean(r.fun[:nfit] ** 2)))
    rows = circuit_residual(P, shots, phi0, detail=True, pool=pool)
    pool.close()
    vals = {**CIRCUIT_HELD, **dict(zip(names, r.x[:nc])), "loop_pickup": CIRCUIT_PICKUP}
    rep = {"circuit_rms_V": rms, "circuit": {"loop_pickup": CIRCUIT_PICKUP,
        "mean_shot_rms_V": float(np.mean([row["rms_V"] for row in rows.values()])),
        "vacuum_55009": vacuum_check(P),
        "shots": rows, "N_aux_joint": vals["N_aux"], "aux_imposed": [s.number for s in shots if aux_current_of(P, s) is not None],
        "phi0_by_shot_Vs": {s.number: round(float(p), 4) for s, p in zip(shots, phi0)} if with_phi0 else None,
        "phi0_sigma_prior_Vs": PHI0_SIGMA if with_phi0 else None}}
    save(vals, rep)
    print("circuit", vals, "rms", rms)
    for n, row in rows.items():
        print(f"   #{n}: {row}" + (f" phi0 {rep['circuit']['phi0_by_shot_Vs'][n]:+.4f}" if with_phi0 else ""))
    return r


# ---------------------------------------------------------------- aux
AUX_SHOTS = (55094, 55118, 54785, 55075, 55107, 55111)       # open-loop waveform, current not recorded
SCOPE_SHOTS = tuple(range(54969, 54985))                      # real_time_pid with the AE Techron scope
SCOPE_CLIP_A = 150.0


@lru_cache(maxsize=None)
def scope_record(n):
    """DAC A [V] and AE Techron current [A] of a real_time_pid shot, offsets removed (data/rtp/)."""
    from pathlib import Path
    d = Path(__file__).with_name("data") / "rtp"
    fa, fb = d / f"{n}_acquisition.csv", d / f"{n}_stabilization-acquisition.csv"
    if not (fa.exists() and fb.exists()):
        return None
    A = np.genfromtxt(fa, delimiter=",", names=True)
    B = np.genfromtxt(fb, delimiter=",", names=True)
    t = B["t_ms"] * 1e-3
    pre = B["t_ms"] < 0
    I = B["aetechron_current_A"] - B["aetechron_current_A"][pre].mean()
    v = np.interp(B["t_ms"], A["t_ms"], A["signallab_ctrl_v"])
    v = v - v[pre].mean()
    return t, v, I


def replay_measured_aux(P, s, t_aux, I_aux, tmax):
    """Transformer with the measured Ip AND the measured AE Techron current imposed."""
    tr = Transformer(P.machine, s.U_cd)
    ip = s.signal("Ip")
    ts = np.arange(0, tmax, H)
    out = np.zeros_like(ts)
    for i, t in enumerate(ts):
        if t >= s.t_cd:
            tr.fire()
        I = np.interp(t, ip[0], ip[1], left=0, right=ip[1][-1])
        out[i] = tr.step(H, "prescribed", Ip_set=max(I, 0.0), aux_active=True,
                         I_aux_cmd=float(np.interp(t, t_aux, I_aux, left=0, right=0)))
    return ts, out


def replay_aux(P, s, tmax, waveform):
    """Transformer with the measured Ip and the AE Techron following a legacy waveform."""
    from gm.simulate import parse_awg, awg_value
    m = P.machine
    tr = Transformer(m, s.U_cd)
    ip = s.signal("Ip")
    wf = parse_awg(waveform)
    ts = np.arange(0, tmax, H)
    out = np.zeros_like(ts)
    for i, t in enumerate(ts):
        if t >= s.t_cd:
            tr.fire()
        I = np.interp(t, ip[0], ip[1], left=0, right=ip[1][-1])
        out[i] = tr.step(H, "prescribed", Ip_set=max(I, 0.0), aux_active=True,
                         I_aux_cmd=m.amp_gain_A_per_V * m.awg_volts_per_unit * awg_value(wf, t))
    return ts, out


def stage_aux():
    """1. Amplifier gain: DAC A vs measured AE Techron current (unclipped samples, |V| > 0.05).
    2. Effective coupling N_aux: U_loop replayed with measured Ip and measured AE Techron current.
    3. Check: the legacy-waveform scale that the Nov-25 open-loop shots imply, against 2.15 V / 14."""
    P0 = params().updated(amp_v_max=1e6, amp_i_max=1e4, amp_tau=1e-6)
    gains, records = {}, {}
    for n in SCOPE_SHOTS:
        rec = scope_record(n)
        if rec is None:
            continue
        t, v, I = rec
        k = (t > 0) & (np.abs(v) > 0.05) & (np.abs(I) < SCOPE_CLIP_A)
        if k.sum() > 1000:
            gains[n] = float(np.sum(v[k] * I[k]) / np.sum(v[k] ** 2))
        Iu = np.where(np.abs(I) >= SCOPE_CLIP_A, 70.0 * v, I)            # clipped: DAC x gain
        Is = np.convolve(Iu, np.ones(1000) / 1000, mode="same")           # 0.5 ms: scope steps
        records[n] = (t[::50], Is[::50])
    gain = float(np.median(list(gains.values())))
    print("aux gain per shot [A/V]:", {k: round(v, 1) for k, v in gains.items()}, "median", round(gain, 1))

    shots = []
    for n, (t, I) in records.items():
        s = load(n)
        if s.t_end and s.duration_ms > 10 and s.signal("Ip")[1].max() > 3e3 and n != 54980:
            shots.append((s, t, I))

    def res(x):
        P = P0.updated(N_aux=x[0])
        r = []
        for s, t, I in shots:
            tu, u = s.signal("U_loop")
            ts, out = replay_measured_aux(P, s, t, I, s.t_end - 0.7e-3)
            k = ts > s.t_cd + 0.2e-3
            r.append((out[k] - np.interp(ts[k], tu, u))[::8] / np.sqrt(k.sum() / 8))
        return np.concatenate(r)

    # N_aux itself is fitted jointly with the core in stage_circuit (since 2026-11-30); here it is
    # refitted on the scope shots alone as a check, and the reported rms uses the joint value.
    r = least_squares(res, [params().machine.N_aux], bounds=([-100], [100]))
    n_scope = float(r.x[0])
    n_aux = params().machine.N_aux
    rms, rms0 = float(np.sqrt(np.mean(res([n_aux]) ** 2))), float(np.sqrt(np.mean(res([0.0]) ** 2)))
    print(f"aux N_aux {n_aux:.2f} effective turns (scope shots alone: {n_scope:.2f}), rms {rms:.3f} V "
          f"(without the AE Techron {rms0:.3f} V), shots {[s.number for s, _, _ in shots]}")

    P1 = params().updated(N_aux=n_aux, amp_gain_A_per_V=gain)
    legacy = [load(n) for n in AUX_SHOTS]

    def res_awg(x):
        P = P1.updated(awg_volts_per_unit=x[0])
        out = []
        for s in legacy:
            tu, u = s.signal("U_loop")
            ts, o = replay_aux(P, s, s.t_end - 0.7e-3, s.waveform("infrastructure.current_stabilization", "waveform"))
            k = ts > s.t_cd + 0.2e-3
            out.append((o[k] - np.interp(ts[k], tu, u))[::8] / np.sqrt(k.sum() / 8))
        return np.concatenate(out)

    ra = least_squares(res_awg, [0.15], bounds=([0.0], [2.0]))
    print(f"aux check: Nov-25 open-loop shots imply {ra.x[0]:.3f} V per waveform unit "
          f"({ra.x[0] * 14 * gain:.0f} A at 14); the #54984 mapping gives {2.15 / 14:.3f} V ({2.15 * gain:.0f} A)")
    save({"amp_gain_A_per_V": gain},
         {"aux": {"gain_by_shot_A_per_V": gains, "gain_median_A_per_V": gain, "N_aux_effective": n_aux,
                  "N_aux_scope_only": n_scope,
                  "rms_V": rms, "rms_without_V": rms0, "fit_shots": [s.number for s, _, _ in shots],
                  "nov25_awg_volts_per_unit": float(ra.x[0]), "mapping_54984_volts_per_unit": 2.15 / 14}})


# ---------------------------------------------------------------- plasma
# Since 2026-11-30 the four long open-loop repeats #55118, #55105, #55107, #55111 are in the set, so the
# late phase (when the core runs out of flux) weighs in, and each shot has its own confinement factor
# exp(z) on C_tau, a nuisance parameter with a 0.3 prior: the same recipe gave loop resistances
# 1.7x apart (#55094 0.30 mOhm, #55105 0.50 mOhm at 20 ms), which no shared parameter can follow.
PLASMA_SHOTS = (55094, 54785, 55039, 55064, 55099, 55074, 55118, 55105, 55107, 55111)
PLASMA_NAMES = ["C_tau", "q_exp", "f_imp", "v_drift", "L_c", "li0", "tau_li"]
NO_END = {"shift_limit": 1e9, "q_hard": 0.0, "greenwald_max": 1e9, "c_shift": 0.0, "phi_quench": 10.0}
Z_PRIOR = 0.3


def plasma_start(s):
    """PlasmaDetection's start, unless it is implausibly early (#55075, #55105 say 1.2 ms, before the
    Ecd bank has driven any current): then the time Ip first exceeds 100 A."""
    if s.t_start and s.t_start >= 2e-3:
        return s.t_start
    tp, ip = s.signal("Ip")
    k = np.nonzero((tp > 2e-3) & (ip > 100))[0]
    return float(tp[k[0]]) if len(k) else s.t_start


def _plasma_one(args):
    P, n = args
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    res = run(sc, shot_params(P, n, confinement=False), h=H, overrides=NO_END)
    t = res.t
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = plasma_start(s), s.t_end - 1e-3
    k = (t >= t0) & (t <= t1)
    e_ip = (res.traces["Ip"][k] - np.interp(t[k], tp, ip)) / 1e3
    e_u = (res.traces["U_loop"][k] - np.interp(t[k], tu, u)) / 0.5
    ts = res.t_start if res.t_start is not None else 0.03
    nn = max(k.sum() // 20, 1)
    late = t[k] >= 0.040
    r = np.concatenate([e_ip[::20] / np.sqrt(nn), 0.5 * e_u[::20] / np.sqrt(nn), [(ts - t0) / 0.5e-3]])
    row = (s.number, round(float(np.sqrt(np.mean(e_ip ** 2))), 2), round(float(np.sqrt(np.mean((e_u * 0.5) ** 2))), 2),
           round(ts * 1e3, 2), round(t0 * 1e3, 2),
           round(float(np.sqrt(np.mean(e_ip[late] ** 2))), 2) if late.any() else None)
    return r, row, e_ip[late]


def plasma_residual(P, shots, detail=False, z=None, pool=None):
    """Ip and U_loop misfit from the plasma start to t_end - 1 ms. z: per-shot log confinement factor.
    detail rows: (shot, Ip rms [kA], U rms [V], start model, start measured [ms], Ip rms from 40 ms [kA])."""
    jobs = [(P if z is None else P.updated(C_tau=P.plasma.C_tau * float(np.exp(z[j]))), s.number) for j, s in enumerate(shots)]
    out = pool.map(_plasma_one, jobs) if pool is not None else [_plasma_one(a) for a in jobs]
    if detail:
        return [row for _, row, _ in out]
    return np.concatenate([r for r, _, _ in out])


def covariance(r, ng, names):
    """Covariance of the first ng parameters of a least_squares result: (J^T J)^-1 s^2 at the solution, s^2 the
    residual variance per degree of freedom; the nuisance parameters after ng are marginalized (block of the inverse)."""
    J = r.jac.toarray() if hasattr(r.jac, "toarray") else np.asarray(r.jac)
    dof = max(J.shape[0] - J.shape[1], 1)
    s2 = 2 * r.cost / dof
    C = np.linalg.pinv(J.T @ J)[:ng, :ng] * s2
    sd = np.sqrt(np.diag(C))
    corr = C / np.outer(sd, sd)
    return {"names": list(names), "value": [float(v) for v in r.x[:ng]], "sigma": [float(v) for v in sd],
            "corr": [[round(float(v), 3) for v in row] for row in corr], "cov": C.tolist(),
            "note": "(J^T J)^-1 s^2 at the solution, s^2 = 2 cost / dof; active bounds make it optimistic"}


PLASMA_PER_SESSION = 3     # round 3: with the particle balance on, up to 3 shots of every Session join PLASMA_SHOTS


def plasma_fit_shots(P):
    """PLASMA_SHOTS; with the particle balance on, plus up to PLASMA_PER_SESSION shots of every Session with
    interferometry (longest, shortest and median duration; no probe-head shots)."""
    shots = list(PLASMA_SHOTS)
    if P.plasma.dens_model != 1:
        return shots
    by = {}
    for n in density_shots():
        s = load(n)
        if n not in probe_shots():
            by.setdefault(session_map().get(n), []).append((s.duration_ms, n))
    for k, v in sorted(by.items(), key=lambda kv: str(kv[0])):
        v = sorted(v)
        pick = {v[0][1], v[-1][1], v[len(v) // 2][1]} if len(v) > 2 else {n for _, n in v}
        shots += [n for n in sorted(pick) if n not in shots][:PLASMA_PER_SESSION]
    return shots


def stage_plasma(with_z=True):
    """Confinement, impurities, avalanche and l_i(t) against Ip, U_loop and the plasma start. Nuisance factors exp(z) on
    C_tau with a Z_PRIOR prior: one per shot (dens_model 0, PLASMA_SHOTS), or one per Session (particle balance on:
    plasma_fit_shots, each shot with its Session's wall inventory, and n_exp fitted too)."""
    from multiprocessing import Pool
    from scipy.sparse import lil_matrix
    P0 = params()
    names = PLASMA_NAMES + (["n_exp"] if P0.plasma.dens_model == 1 else [])
    shots = [load(n) for n in plasma_fit_shots(P0)]
    groups = ([session_map().get(s.number) for s in shots] if P0.plasma.dens_model == 1 else [s.number for s in shots])
    keys = sorted(set(groups), key=str)
    gi = np.array([keys.index(g) for g in groups])
    ng, ns = len(names), len(keys)
    x0 = [getattr(P0.plasma, k) for k in names] + ([0.0] * ns if with_z else [])
    pool = Pool(8)

    def split(x):
        return P0.updated(**dict(zip(names, x[:ng]))), (np.asarray(x[ng:])[gi] if with_z else None)

    def res(x):
        P, z = split(x)
        r = plasma_residual(P, shots, z=z, pool=pool)
        return np.concatenate([r, np.asarray(x[ng:]) / Z_PRIOR * 0.3]) if with_z else r

    xs = [0.5, 0.3, 0.01, 1e5, 20, 0.5, 2e-3] + ([0.2] if ng > 7 else []) + [0.1] * (ns if with_z else 0)
    lo = [0.2, -1.0, 0.003, 2e4, 34, 0.1, 0.3e-3] + ([-1.0] if ng > 7 else []) + [-1.5] * (ns if with_z else 0)
    hi = [100, 3.0, 0.3, 5e6, 2000, 6.0, 30e-3] + ([2.0] if ng > 7 else []) + [1.5] * (ns if with_z else 0)
    x0 = list(np.clip(x0, lo, hi))
    sp = None
    if with_z:
        sizes = [len(plasma_residual(P0, [s])) for s in shots]
        m = sum(sizes) + ns
        sp = lil_matrix((m, ng + ns), dtype=int)
        sp[:, :ng] = 1
        i0 = 0
        for j, nrow in enumerate(sizes):
            sp[i0:i0 + nrow, ng + gi[j]] = 1
            i0 += nrow
        for j in range(ns):
            sp[m - ns + j, ng + j] = 1
    r = least_squares(res, x0, x_scale=xs, bounds=(lo, hi), max_nfev=80, diff_step=0.05, jac_sparsity=sp)
    cov = covariance(r, ng, names)
    q_ref, i, j = P0.plasma.q_ref, names.index("C_tau"), names.index("q_exp")
    T = np.eye(ng)       # the same covariance in the old parametrization, C_tau' = C_tau q_ref^-q_exp, for comparison
    T[i, i] = q_ref ** -r.x[j]
    T[i, j] = -r.x[i] * q_ref ** -r.x[j] * np.log(q_ref)
    C = np.array(cov["cov"])
    C_old = T @ C @ T.T
    cov["corr_C_tau_q_exp_old_parametrization"] = round(float(C_old[i, j] / np.sqrt(C_old[i, i] * C_old[j, j])), 3)
    P, z = split(r.x)
    rows = plasma_residual(P, shots, z=z, pool=pool, detail=True)
    nominal = plasma_residual(P, shots, pool=pool, detail=True)
    pool.close()
    zg = {str(k): round(float(v), 3) for k, v in zip(keys, r.x[ng:])} if with_z else None
    vals = dict(zip(names, r.x[:ng]))
    if with_z and P0.plasma.dens_model != 1:
        vals["C_tau_sigma"] = float(np.std(r.x[ng:]))       # with Sessions, stage wall sets the spreads
    save(vals, {"plasma_rms_by_shot": [list(x[:5]) for x in nominal],
                "plasma": {"rows_note": "shot, Ip rms kA, U rms V, start model ms, start meas ms, Ip rms from 40 ms",
                           "shots": [s.number for s in shots], "factor_groups": "Session" if P0.plasma.dens_model == 1 else "shot",
                           "nominal": nominal, "with_confinement_factor": rows,
                           "log_C_tau_by_shot" if P0.plasma.dens_model != 1 else "log_C_tau_by_session": zg,
                           "covariance": cov}})
    print("plasma 1-sigma", dict(zip(names, np.round(cov["sigma"], 3))), "corr(C_tau, q_exp)", cov["corr"][0][1])
    print("plasma", {k: round(float(v), 4) for k, v in vals.items()}, "log C_tau by group", zg)
    for row, row0 in zip(rows, nominal):
        print("   shot %d  Ip rms %.2f kA  U rms %.2f V  start model %.2f / meas %.2f ms  late %s" % row,
              "| nominal Ip rms %.2f late %s" % (row0[1], row0[5]))


# ---------------------------------------------------------------- density
# Until round 3 (2026-11-30): fuel_fraction against 5 shots, 4-12 ms, report only (the fill-to-target model cannot
# follow the rise). Since round 3: the particle balance (gm/params.py dens_model 1) against the interferometry of every
# cached plasma shot (fetch_shots.py --density, data/ne/<shot>.csv: t [ms], ne_lav [m^-3], 0.1 ms means).
DENS_NAMES = ["fuel_fraction", "tau_p", "recycling", "k_wall", "k_wall_exp"]
DENS_X0 = [0.25, 3e-3, 0.85, 20.0, 1.0]
DENS_LO = [0.05, 0.3e-3, 0.0, 0.1, 0.0]
DENS_HI = [1.0, 50e-3, 0.995, 2000.0, 4.0]
DENS_SCALE = [0.05, 2e-3, 0.05, 10.0, 0.3]
DENS_ABS, DENS_REL = 0.3e18, 0.2       # residual unit: 0.3e18 + 20 % of the measured value
DENS_Q_PRIOR = 2.0                     # sd of log wall_inventory about the Sessions' mean (only matters for 1-2 shot Sessions)


def measured_ne(n, t):
    """Measured ne_lav [m^-3] at t [s] (0.1 ms means), its pre-breakdown offset removed; None without a record."""
    f = Path(__file__).with_name("data") / "ne" / f"{n}.csv"
    if not f.exists():
        return None
    a = np.loadtxt(f, delimiter=",", ndmin=2)
    pre = a[(a[:, 0] > -2) & (a[:, 0] < 0.5), 1]
    return np.interp(t * 1e3, a[:, 0], a[:, 1]) - (float(np.median(pre)) if len(pre) else 0.0)


def density_shots():
    return [n for n in wall_shots() if (Path(__file__).with_name("data") / "ne" / f"{n}.csv").exists()]


def _density_one(args):
    """ne misfit (model - measured) / (DENS_ABS + DENS_REL measured), 0.5 ms samples from 1 ms after the measured start
    to 1 ms before the measured end (ends off), weighted so each shot counts the same."""
    P, n = args
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    r = run(sc, P, h=H, overrides=NO_END)
    t = np.arange(plasma_start(s) + 1e-3, s.t_end - 1e-3, 0.5e-3)
    m = measured_ne(n, t)
    e = (np.interp(t, r.t, r.traces["ne"]) - m) / (DENS_ABS + DENS_REL * np.abs(m))
    return e / np.sqrt(max(len(e), 1) / 20)


def stage_density():
    """The particle balance's shared constants (DENS_NAMES) and one wall_inventory per Session against the measured
    ne_lav of every cached plasma shot with interferometry. Writes dens_model 1, the constants, the Session inventories
    (report wall.session_wall_inventory), their median as wall_inventory and their spread as wall_inventory_sigma."""
    from multiprocessing import Pool
    from scipy.sparse import lil_matrix
    P0 = params().updated(dens_model=1)
    shots = density_shots()
    ses = {}
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    sn = {e["shot"]: e.get("session_number") for e in idx}
    for n in shots:
        ses.setdefault(sn.get(n), []).append(n)
    keys = sorted(ses)
    ng, nsess = len(DENS_NAMES), len(keys)
    col = {n: ng + keys.index(sn.get(n)) for n in shots}
    pool = Pool(8)
    sizes = [len(x) for x in pool.map(_density_one, [(P0, n) for n in shots])]

    def split(x):
        return dict(zip(DENS_NAMES, x[:ng])), np.asarray(x[ng:])

    def res(x):
        g, lq = split(x)
        P = P0.updated(**g)
        out = pool.map(_density_one, [(P.updated(wall_inventory=float(np.exp(lq[col[n] - ng]))), n) for n in shots])
        return np.concatenate(out + [(lq - np.mean(lq)) / DENS_Q_PRIOR])

    m = sum(sizes) + nsess
    sp = lil_matrix((m, ng + nsess), dtype=int)
    sp[:, :ng] = 1
    i0 = 0
    for n, k in zip(shots, sizes):
        sp[i0:i0 + k, col[n]] = 1
        i0 += k
    sp[sum(sizes):, ng:] = 1
    warm = params().plasma.dens_model == 1          # a refit starts from the last one
    inv0 = session_inventory()
    x0 = ([getattr(P0.plasma, k) for k in DENS_NAMES] if warm else list(DENS_X0)) + \
         [float(np.log(max(inv0.get(k, P0.plasma.wall_inventory) if warm else 1.0, 1e-2))) for k in keys]
    x0 = list(np.clip(x0, DENS_LO + [-6] * nsess, DENS_HI + [4] * nsess))
    r0 = res(x0)
    legacy = np.concatenate(pool.map(_density_one, [(params().updated(dens_model=0), n) for n in shots]))
    r = least_squares(res, x0, x_scale=DENS_SCALE + [0.5] * nsess, bounds=(DENS_LO + [-6] * nsess, DENS_HI + [4] * nsess),
                      diff_step=0.03, max_nfev=30 if warm else 60, jac_sparsity=sp)
    g, lq = split(r.x)
    Pf = P0.updated(**g)
    per_shot = pool.map(_density_one, [(Pf.updated(wall_inventory=float(np.exp(lq[col[n] - ng]))), n) for n in shots])
    pool.close()
    cov = covariance(r, ng, DENS_NAMES)
    inv = {str(k): round(float(np.exp(v)), 3) for k, v in zip(keys, lq)}
    rms = lambda v: float(np.sqrt(np.mean(np.asarray(v) ** 2)))
    nr = sum(sizes)
    out = {"shots": len(shots), "sessions": nsess, "session_wall_inventory_1e18": inv,
           "session_n": {str(k): len(ses[k]) for k in keys},
           "rms_legacy": rms(legacy), "rms_start": rms(r0[:nr]), "rms": rms(r.fun[:nr]),
           "rms_by_shot": {str(n): round(rms(e), 2) for n, e in zip(shots, per_shot)},
           "covariance": cov, "residual_unit": "0.3e18 + 20 % of the measured ne_lav; each shot weighted as 20 samples"}
    lqs = np.array([v for k, v in zip(keys, lq) if len(ses[k]) >= 3])
    vals = {**g, "dens_model": 1, "wall_inventory": float(np.exp(np.median(lqs))), "wall_inventory_sigma": robust_sd(lqs)}
    save(vals, {"density": out})
    print("density", {k: round(float(v), 4) for k, v in g.items()}, f"rms legacy {out['rms_legacy']:.2f} start "
          f"{out['rms_start']:.2f} fitted {out['rms']:.2f}; wall_inventory median {vals['wall_inventory']:.2f}e18, "
          f"sd(log) {vals['wall_inventory_sigma']:.2f}")
    for k in keys:
        print(f"   Session {k}: n {len(ses[k])}  wall inventory {inv[str(k)]:.2f}e18")


# ---------------------------------------------------------------- wall (per-Session confinement factor)
# One confinement factor exp(z) on C_tau per cached plasma shot, fitted alone on its Ip and U_loop (start to 1 ms
# before the end, ends off), then split into a Session part and a within-Session part. Why C_tau and not f_imp:
# at the flat-top Te (150-270 eV) f_imp x3 changes U_loop by < 0.2 V (the radiation peaks at low Te and the higher
# Zeff is offset by a hotter plasma), while #54739 (Session 4774, before the bake and glow) needs U_loop +1 V.
WALL_MIN_MS = 10.0
WALL_Z_BOUND = 1.6


def wall_shots():
    """Cached, usable shots with a plasma of WALL_MIN_MS or more (validate.usable), no probe in the chamber."""
    from validate import usable
    out = []
    for f in sorted((Path(__file__).with_name("data")).glob("5*.npz")):
        if int(f.stem) in probe_shots():
            continue
        try:
            s = load(int(f.stem))
        except Exception:
            continue
        if s.params and usable(s) and s.duration_ms >= WALL_MIN_MS and s.t_start:
            out.append(s.number)
    return out


def _wall_one(args):
    """Per-shot log confinement factor: minimizes the Ip (1 kA) + U_loop (0.5 V) misfit."""
    P, n = args
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = plasma_start(s), s.t_end - 1e-3

    def cost(z):
        r = run(sc, shot_params(P, n, confinement=False).updated(C_tau=P.plasma.C_tau * float(np.exp(z))), h=H, overrides=NO_END)
        k = (r.t >= t0) & (r.t <= t1)
        e = np.concatenate([(r.traces["Ip"][k] - np.interp(r.t[k], tp, ip)) / 1e3,
                            0.5 * (r.traces["U_loop"][k] - np.interp(r.t[k], tu, u)) / 0.5])
        return float(np.mean(e ** 2))
    c0 = cost(0.0)
    r = minimize_scalar(cost, bounds=(-WALL_Z_BOUND, WALL_Z_BOUND), method="bounded", options={"xatol": 0.02})
    return n, float(r.x), float(np.sqrt(c0)), float(np.sqrt(r.fun))


def robust_sd(x):
    x = np.asarray(x, float)
    return float(1.4826 * np.median(np.abs(x - np.median(x)))) if len(x) > 1 else 0.0


def wall_factors():
    """{session: log factor} from stage wall (empty before it ran)."""
    rep = json.loads(FITTED.read_text())["report"].get("wall") if FITTED.exists() else None
    return {int(k): v for k, v in (rep or {}).get("session_log_factor", {}).items()}


def session_of(n):
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    return {e["shot"]: e.get("session_number") for e in idx}.get(n)


def stage_wall():
    """Per-shot confinement factors of every cached plasma shot; the Session factor is their median in the Session,
    the within-Session spread the robust sd of the rest. Leave-one-out test: each shot's misfit with the median of the
    OTHER shots of its Session, against no factor. Writes C_tau_sigma (within Session) and C_tau_sigma_session."""
    from multiprocessing import Pool
    P = params()
    shots = wall_shots()
    with Pool(8) as pool:
        rows = pool.map(_wall_one, [(P, n) for n in shots], chunksize=1)
        idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
        ses = {e["shot"]: e.get("session_number") for e in idx}
        z = {n: zz for n, zz, _, _ in rows}
        by = {}
        for n, zz, _, _ in rows:
            by.setdefault(ses.get(n), []).append(n)
        loo = {}
        for n in shots:
            others = [z[m] for m in by[ses.get(n)] if m != n]
            loo[n] = float(np.median(others)) if others else 0.0
        # misfit of each shot with its leave-one-out Session factor (shots whose Session has others)
        test = [n for n in shots if len(by[ses.get(n)]) > 1]
        loo_rms = pool.map(_wall_cost_at, [(P, n, loo[n]) for n in test], chunksize=1)
    base = {n: c0 for n, _, c0, _ in rows}
    best = {n: c1 for n, _, _, c1 in rows}
    fac = {k: float(np.median([z[n] for n in v])) for k, v in by.items() if k is not None}
    within = [z[n] - fac[ses[n]] for n in shots if ses.get(n) in fac and len(by[ses[n]]) > 1]
    sd_within, sd_between = robust_sd(within), robust_sd(list(fac.values()))
    # Session failure fraction (no plasma or < 5 ms, every usable indexed shot) against the Session factor
    fail = {}
    for e in idx:
        if bd_usable(e):
            d = 0.0 if e["b_plasma"] == 0 else (e["t_plasma_duration"] or 0.0)
            fail.setdefault(e.get("session_number"), []).append(d < BD_FAIL_MS[0])
    common = [k for k in fac if k in fail and len(fail[k]) >= 5]
    corr_fail = float(np.corrcoef([fac[k] for k in common], [np.mean(fail[k]) for k in common])[0, 1]) if len(common) > 2 else None
    order = sorted(fac)
    persist = [(fac[a], fac[b]) for a, b in zip(order, order[1:])]
    corr_persist = float(np.corrcoef(*zip(*persist))[0, 1]) if len(persist) > 2 else None
    out = {"shots": len(shots), "sessions": len(fac),
           "session_log_factor": {str(k): round(v, 3) for k, v in sorted(fac.items())},
           "session_n": {str(k): len(v) for k, v in sorted(by.items(), key=lambda kv: str(kv[0]))},
           "shot_log_factor": {str(n): round(z[n], 3) for n in shots},
           "sd_within_session": sd_within, "sd_between_sessions": sd_between,
           "misfit_rms_no_factor_median": float(np.median([base[n] for n in test])),
           "misfit_rms_session_loo_median": float(np.median(loo_rms)),
           "misfit_rms_own_factor_median": float(np.median([best[n] for n in test])),
           "loo_better_fraction": float(np.mean([a < base[n] for a, n in zip(loo_rms, test)])),
           "corr_session_factor_vs_failure_fraction": corr_fail, "failure_sessions": len(common),
           "corr_consecutive_sessions": corr_persist,
           "note": "log C_tau factor; misfit = rms of Ip [kA] and U_loop/1 V, start to t_end - 1 ms, ends off"}
    save({"C_tau_sigma": sd_within, "C_tau_sigma_session": sd_between}, {"wall": out})
    print(f"wall: {len(shots)} shots, {len(fac)} Sessions; sd within {sd_within:.3f}, between {sd_between:.3f}; misfit "
          f"median no factor {out['misfit_rms_no_factor_median']:.2f}, Session (leave-one-out) "
          f"{out['misfit_rms_session_loo_median']:.2f}, own {out['misfit_rms_own_factor_median']:.2f}; LOO better on "
          f"{out['loo_better_fraction']:.0%}; corr(factor, failures) {corr_fail}, consecutive Sessions {corr_persist}")
    for k in order:
        print(f"   Session {k}: n {len(by[k])}  log factor {fac[k]:+.2f}  "
              f"failures {np.mean(fail[k]) if k in fail else float('nan'):.2f} of {len(fail.get(k, []))}")


def _wall_cost_at(args):
    P, n, zz = args
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = plasma_start(s), s.t_end - 1e-3
    r = run(sc, shot_params(P, n, confinement=False).updated(C_tau=P.plasma.C_tau * float(np.exp(zz))), h=H, overrides=NO_END)
    k = (r.t >= t0) & (r.t <= t1)
    e = np.concatenate([(r.traces["Ip"][k] - np.interp(r.t[k], tp, ip)) / 1e3,
                        0.5 * (r.traces["U_loop"][k] - np.interp(r.t[k], tu, u)) / 0.5])
    return float(np.sqrt(np.mean(e ** 2)))


# ---------------------------------------------------------------- position
NO_QUENCH = {"phi_quench": 10.0}    # position is judged on the column alone: the flux quench would mask #55094's end
UNSTABILIZED = (55074, 55064, 54969, 54970, 54971, 54972, 54975, 54976, 54978, 54981, 54983)


HIGH_CURRENT = (54785, 55039)       # 12 and 15 kA (IMPROVEMENTS item 9)
# g_radial held (2026-11-30): with it free (0.15/0.2/0.3) the feasible point closest on #55094 has g 0.3, kappa_sat 0,
# but then the #55105-#55118 repeats run ~4 ms long and stages scatter/termination settle at 6.5/57; at g 0.2 the
# feasible point (kappa_sat 0.3) gives 4.8/25. The end times alone cannot tell the two apart.
G_RADIAL = 0.2


def _end_one(args):
    P, n = args
    s = load(n)
    r = run(scenario_of(s, record_ms=s.t_end * 1e3 + 8), P, h=H, overrides=NO_QUENCH)
    return r.t_end if r.t_end else r.t[-1]


def stage_position():
    """Grid over kappa_iron, kappa_sat (the share of the iron's B_v support kept when the core saturates), c_shift
    and g_radial, scored on end times with the flux quench off (the column alone): the shots WITHOUT position control
    (#55074, #55064 and the real_time_pid shots 54969-54983, their PID and AE Techron included) within 2.5 ms rms,
    #55094 (2 ms) and #55039 (3 ms), and #54785 not ending before its measured end (3 ms; its end is the quench's
    business). The vertical constants come from stage camera; there is no radial position measurement the model can
    use (the camera's radial centroid does not follow the Mirnov r, see stage camera)."""
    import itertools
    from multiprocessing import Pool
    P0 = params()
    shots = list(UNSTABILIZED) + [55094, *HIGH_CURRENT]
    meas = np.array([load(n).t_end for n in shots])
    nu = len(UNSTABILIZED)
    grid = list(itertools.product((0.8, 1.0), (0.0, 0.1, 0.2, 0.3, 0.4, 0.5), np.round(np.arange(0.7, 1.31, 0.05), 2),
                                  (G_RADIAL,)))
    with Pool(8) as pool:
        flat = pool.map(_end_one, [(P0.updated(kappa_iron=k, kappa_sat=ks, c_shift=c, g_radial_mT=g), n)
                                   for k, ks, c, g in grid for n in shots])
    ends = np.array(flat).reshape(len(grid), len(shots))
    # the done criteria (unstabilized <= 2.5 ms rms, #55039 within 3 ms, #54785 not more than 3 ms early) as hard
    # constraints; among the points that meet them, the one closest to #55094's end. None: the weighted score.
    best, feasible = None, []
    for g, e in zip(grid, ends):
        d = (e - meas) * 1e3
        rms_u = float(np.sqrt(np.mean(d[:nu] ** 2)))
        ok = rms_u <= 2.5 and abs(d[nu + 2]) <= 3 and d[nu + 1] >= -3
        score = abs(d[nu]) if ok else 1e3 + (rms_u / 2.5) ** 2 + (d[nu] / 2) ** 2 + (d[nu + 2] / 3) ** 2 + (min(d[nu + 1], 0) / 3) ** 2
        if ok:
            feasible.append((round(abs(d[nu]), 1), g, round(rms_u, 2), np.round(d[nu:], 1).tolist()))
        if best is None or score < best[0]:
            best = (score, g, rms_u, d)
    for row in sorted(feasible, key=lambda x: x[0])[:8]:
        print("   feasible", row)
    score, (kappa, ks, c, g), rms_u, d = best
    save({"kappa_iron": kappa, "kappa_sat": ks, "c_shift": c, "g_radial_mT": g},
         {"position": {"kappa_iron": kappa, "kappa_sat": ks, "c_shift": c, "g_radial_mT": g,
                       "unstabilized_end_ms": {n: [round(float(x) * 1e3, 1), round(float(m) * 1e3, 1)]
                                               for n, x, m in zip(shots[:nu], ends[grid.index((kappa, ks, c, g))], meas)},
                       "unstabilized_rms_ms": rms_u, "55094_end_ms": float(meas[nu] * 1e3 + d[nu]),
                       "high_current_end_ms": {n: [round(float(meas[nu + 1 + j] * 1e3 + d[nu + 1 + j]), 1),
                                                   round(float(meas[nu + 1 + j]) * 1e3, 1)] for j, n in enumerate(HIGH_CURRENT)},
                       "n_feasible": len(feasible),
                       "note": "flux quench off; model end at the record end (+8 ms) means the column outlasts it"}})
    print("position", dict(kappa_iron=kappa, kappa_sat=ks, c_shift=c, g_radial_mT=g), f"unstabilized rms {rms_u:.1f} ms",
          "55094 / 54785 / 55039 end - measured [ms]:", np.round(d[nu:], 1))


# ---------------------------------------------------------------- camera (vertical position)
# Fast-camera emission centroids, data/position/<shot>_Camera{Radial,Vertical}Position.csv (fetch_shots.py; first row
# is a junk header, |x| > 95 mm is outside the chamber). On #53022, which also has the legacy limiter-Mirnov position,
# the camera's RADIAL centroid does not follow the Mirnov r (correlation -0.09) and sits 20-40 mm outboard of it; the
# VERTICAL one does (correlation 0.61, slope 0.5). So only z is used, as motion: a free common offset z0.
CAM_SIGMA_MM = 15.0      # z scatter between shots with identical requests (440 pairs, median; offset removed 13 mm)
CAM_MAX_SHOTS = 40


def camera_z(n):
    f = Path(__file__).with_name("data") / "position" / f"{n}_CameraVerticalPosition.csv"
    if not f.exists():
        return None
    a = np.genfromtxt(f, delimiter=",", skip_header=1)
    if a.ndim != 2:
        return None
    a = a[np.isfinite(a).all(axis=1) & (np.abs(a[:, 1]) < 95)]
    return a if len(a) > 50 else None


def camera_shots():
    """Shots with a camera z record, a plasma of at least 15 ms and Conductor parameters (cached), thinned to
    CAM_MAX_SHOTS spread over the campaign."""
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    out = [e["shot"] for e in idx if (e.get("t_plasma_duration") or 0) >= 15 and e.get("U_CD_final") and e["shot"] not in probe_shots()
           and (Path(__file__).with_name("data") / f"{e['shot']}.npz").exists() and camera_z(e["shot"]) is not None]
    step = max(1, len(out) // CAM_MAX_SHOTS)
    return out[::step][:CAM_MAX_SHOTS]


def _camera_one(args):
    """Model z and measured z (1 ms medians) from 3 ms after the start to 1 ms before the end, where both exist."""
    P, n = args
    s = load(n)
    a = camera_z(n)
    r = run(scenario_of(s, record_ms=s.t_end * 1e3 + 3), P, h=H, overrides=NO_QUENCH)
    t_end_model = r.t_end if r.t_end else r.t[-1]
    tt = np.arange(s.t_start * 1e3 + 3, min(s.t_end * 1e3 - 1, t_end_model * 1e3, a[-1, 0]), 1.0)
    meas = np.array([np.median(a[(a[:, 0] >= t) & (a[:, 0] < t + 1), 1]) if np.sum((a[:, 0] >= t) & (a[:, 0] < t + 1)) >= 3
                     else np.nan for t in tt])
    model = np.interp(tt + 0.5, r.t * 1e3, r.traces["z_mm"])
    k = np.isfinite(meas)
    return n, model[k], meas[k]


def stage_camera():
    """br_stray_rel and g_vertical_mT (and a common camera offset z0) against the camera's vertical position on up to
    40 shots, c_shift and the radial constants as stage position left them. The per-shot test is against
    CAM_SIGMA_MM; the shot ensemble is what constrains the two constants."""
    from multiprocessing import Pool
    P0 = params()
    shots = camera_shots()
    pos = {n: bool((load(n).params.get("infrastructure.position_stabilization") or {}).get("vertical_waveform"))
           for n in shots}
    pool = Pool(8)

    def evaluate(x):
        P = P0.updated(br_stray_rel=x[0], g_vertical_mT=x[1])
        return pool.map(_camera_one, [(P, n) for n in shots])

    def res(x):
        rows = evaluate(x)
        return np.concatenate([(m - z - x[2]) / CAM_SIGMA_MM for _, m, z in rows])

    x0 = [P0.plasma.br_stray_rel, P0.plasma.g_vertical_mT, 0.0]
    rows0 = evaluate(x0)
    z0_start = float(np.median(np.concatenate([z - m for _, m, z in rows0])))
    x0[2] = -z0_start
    r = least_squares(res, x0, x_scale=[0.1, 0.05, 5.0], bounds=([-2, -1, -60], [2, 1, 60]), diff_step=0.05,
                      max_nfev=40)
    cov = covariance(r, 3, ["br_stray_rel", "g_vertical_mT", "z0_mm"])
    rows = evaluate(r.x)
    pool.close()

    def per_shot(rows, z0):
        return {n: round(float(np.sqrt(np.mean((m - z - z0) ** 2))), 1) for n, m, z in rows if len(m)}
    before, after = per_shot(rows0, x0[2]), per_shot(rows, r.x[2])
    within = [n for n, v in after.items() if v <= CAM_SIGMA_MM]
    allz = np.concatenate([z for _, _, z in rows])
    save({"br_stray_rel": r.x[0], "g_vertical_mT": r.x[1]},
         {"camera": {"shots": shots, "sigma_mm": CAM_SIGMA_MM, "z0_mm": float(r.x[2]), "covariance": cov,
                     "rms_by_shot_mm": after, "rms_by_shot_before_mm": before,
                     "within_sigma": len(within), "within_sigma_with_vertical_waveform": sum(pos[n] for n in within),
                     "measured_z_spread_mm": float(np.std(allz)),
                     "53022_camera_vs_mirnov": {"corr_r": -0.09, "corr_z": 0.61, "slope_z": 0.50},
                     "note": "camera radial centroid not used (does not follow the Mirnov r on #53022)"}})
    print("camera", dict(zip(["br_stray_rel", "g_vertical_mT", "z0_mm"], np.round(r.x, 3))), "1-sigma",
          np.round(cov["sigma"], 3), f"within {CAM_SIGMA_MM} mm: {len(within)}/{len(after)} "
          f"({sum(pos[n] for n in within)} with a vertical waveform); median rms {np.median(list(after.values())):.1f} mm "
          f"(before {np.median(list(before.values())):.1f}); spread of measured z {np.std(allz):.1f} mm")


# ---------------------------------------------------------------- runaway
RE_END_MS = 55.0         # fitted on shots that run to the flux limit (measured end >= 55 ms): 1.0-2.9 kA tails.
RE_TAIL_MAX_KA = 4.0     # above this the "tail" is a plasma-detection error (#54765, #54774: t_end in the flat top)
# Of the ~125 cached shots that end from above 4 kA with record after the end, about 44 % keep > 0.5 kA; the tail
# goes with long shots and a low U_loop/Ip before the end, the ones ending at 20-35 ms on a resistive U_loop keep
# none. The model makes a beam at every thermal quench, so it cannot say which shot keeps one (README 2026-11-30).


def measured_tail_kA(s):
    """Mean Ip 1-3 ms after the measured end, or None (less than 3 ms of record after it)."""
    t, ip = s.signal("Ip")
    k = (t > s.t_end + 1e-3) & (t < s.t_end + 3e-3)
    return float(np.mean(ip[k])) / 1e3 if k.sum() > 10 else None


def runaway_shots():
    """Cached Conductor shots that end at or after RE_END_MS from above 4 kA, with 3 ms of record after the end."""
    out = []
    for f in sorted((Path(__file__).with_name("data")).glob("5*.npz")):
        n = int(f.stem)
        if n in probe_shots():
            continue
        try:
            s = load(n)
        except Exception:
            continue
        if not s.params or not s.t_end or s.t_end * 1e3 < RE_END_MS or s.signal("Ip") is None or not s.U_cd:
            continue
        t, ip = s.signal("Ip")
        pre = ip[(t > s.t_end - 2.5e-3) & (t < s.t_end - 1.5e-3)]
        tail = measured_tail_kA(s)
        if len(pre) and np.mean(pre) > 4000 and tail is not None and tail < RE_TAIL_MAX_KA:
            out.append(n)
    return out


def _runaway_one(args):
    P, n = args
    s = load(n)
    r = run(scenario_of(s, record_ms=s.t_end * 1e3 + 6), P, h=H)
    return n, r.summary.get("re_tail_kA"), measured_tail_kA(s), float(np.max(r.traces["I_re"])) / 1e3, r.duration_ms, \
        s.duration_ms


def stage_runaway():
    """re_factor (Dreicer multiplier) so the beam left after the thermal quench matches the measured 1-3 ms tail of
    the shots that run to the flux limit (runaway_shots). A run that ends without a beam counts as tail 0.
    Report only: the fitted value is not written to the constants (see the note at save)."""
    from multiprocessing import Pool
    P0 = params()
    shots = runaway_shots()
    with Pool(8) as pool:
        def rows_at(lf):
            return pool.map(_runaway_one, [(P0.updated(re_factor=10 ** lf), n) for n in shots])

        def cost(lf):
            rows = rows_at(lf)
            return float(np.mean([((m or 0.0) - t) ** 2 for _, m, t, _, _, _ in rows]))
        r = minimize_scalar(cost, bounds=(-4, -1.5), method="bounded", options={"xatol": 0.03})
        rows = rows_at(r.x)
        rows0 = rows_at(-9)
    f = 10 ** float(r.x)
    tm = np.array([m or 0.0 for _, m, _, _, _, _ in rows]); tt = np.array([t for _, _, t, _, _, _ in rows])
    # Reported, not adopted (2026-11-30): refitting stage plasma with the beam on moves q_exp 2.1 -> 1.2 and tau_li
    # 17 -> 1.5 ms, and the beam then holds ~45 % of Ip in the ramp-up (KB: I_RE < 2 kA), starving the ohmic heating
    # in burn-through: 26/40 repeat copies collapse (9/40 without), stage scatter cannot reach the measured failure
    # rate (score 46 vs 4.8). Generation during the ramp-up is not constrained by any data here.
    save({}, {"runaway": {
        "adopted": False, "re_factor": f, "shots": shots, "tail_rms_kA": float(np.sqrt(np.mean((tm - tt) ** 2))),
        "tail_measured_kA_median": float(np.median(tt)), "tail_model_kA_median": float(np.median(tm)),
        "I_re_max_kA_median": float(np.median([x[3] for x in rows])),
        "duration_change_ms_median": float(np.median([a[4] - b[4] for a, b in zip(rows, rows0)])),
        "rows": [[n, m, round(t, 3), round(x, 2), round(d, 1), round(dm, 1)] for n, m, t, x, d, dm in rows],
        "rows_note": "shot, model tail kA, measured tail kA, model I_re max kA, model / measured duration ms"}})
    print(f"runaway re_factor {f:.2e}: tail rms {np.sqrt(np.mean((tm - tt) ** 2)):.2f} kA, median model {np.median(tm):.2f} "
          f"/ measured {np.median(tt):.2f} kA, I_re max median {np.median([x[3] for x in rows]):.2f} kA, "
          f"duration change {np.median([a[4] - b[4] for a, b in zip(rows, rows0)]):+.1f} ms (median)")


# ---------------------------------------------------------------- breakdown (report only)
BD_FAIL_MS = (5.0, 10.0)            # a shot "fails": no plasma, or one shorter than this
BD_U_BINS = (0, 300, 340, 390, 430, 470, 1e4)
BD_P_BINS = (0, 9, 11, 13, 1e3)


def bd_usable(e):
    p = e.get("parameters") or {}
    tef = p.get("infrastructure.toroidal_electric_field") or {}
    wg = p.get("infrastructure.working_gas") or {}
    trg = p.get("infrastructure.triggering") or {}
    return (e["outcome"] == "completed" and e["b_plasma"] is not None and wg.get("gas") == "H2"
            and tef.get("connect_primary") == 1.0 and (e["U_CD_final"] or 0) >= 150 and (wg.get("pressure_mpa") or 0) >= 3
            and (e["U_Bt_final"] or 0) >= 300 and trg.get("ecd_delay_us") is not None)


def _bd_one(args):
    from gm.shots import Shot
    P, e, n = args
    s = Shot(e["shot"], e, {})
    sc, _ = as_run(s, scenario_of(s, record_ms=s.t_cd * 1e3 + 4 + max(BD_FAIL_MS)))
    known = session_known(e["shot"])            # the Session's wall from its own shots, else the spread between Sessions
    d = np.array([r.duration_ms for r in run_many(sc, n, shot_params(P, e["shot"]), seed=e["shot"], h=H, session_known=known)])
    return [float(np.mean(d < f)) for f in BD_FAIL_MS]


def stage_breakdown(n=12):
    """Breakdown and burn-through failures of every usable Conductor-era shot (data/conductor_index.json, fetch_shots.py
    --index) against run_many on each shot's own request (n copies): failure fraction in U_CD_final and pressure bins,
    and a logistic fit of the measured failures. Report only: nothing is adopted."""
    from multiprocessing import Pool
    from scipy.optimize import minimize
    idx = [e for e in json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
           if bd_usable(e) and e["shot"] not in probe_shots()]
    P = params()
    with Pool(8) as pool:
        model = pool.map(_bd_one, [(P, e, n) for e in idx])
    U = np.array([e["U_CD_final"] for e in idx])
    p = np.array([e["parameters"]["infrastructure.working_gas"]["pressure_mpa"] for e in idx])
    dur = np.array([0.0 if e["b_plasma"] == 0 else (e["t_plasma_duration"] or 0.0) for e in idx])
    out = {"n_shots": len(idx), "copies": n, "bins": {}}
    for j, f in enumerate(BD_FAIL_MS):
        fail = dur < f
        mf = np.array([m[j] for m in model])
        rows = []
        for name, x, edges in (("U_CD_final", U, BD_U_BINS), ("pressure_mpa", p, BD_P_BINS)):
            for lo, hi in zip(edges, edges[1:]):
                k = (x >= lo) & (x < hi)
                if k.sum() < 3:
                    continue
                m = float(np.mean(fail[k]))
                se = float(np.sqrt(max(m * (1 - m), 1 / k.sum()) / k.sum()))
                rows.append({"by": name, "lo": lo, "hi": hi, "n": int(k.sum()), "measured": round(m, 3),
                             "binomial_se": round(se, 3), "model": round(float(np.mean(mf[k])), 3),
                             "within": bool(abs(np.mean(mf[k]) - m) <= se)})
        out["bins"][f"shorter_than_{f:g}_ms"] = rows
        print(f"breakdown: failure = no plasma or < {f:g} ms")
        for r in rows:
            print(f"   {r['by']:12s} {r['lo']:>5g}-{r['hi']:<6g} n={r['n']:3d}  measured {r['measured']:.2f} +- "
                  f"{r['binomial_se']:.2f}  model {r['model']:.2f}  {'OK' if r['within'] else ''}")
    # logistic fit of the measured failures (< 5 ms): logit P = b0 + b1 u + b2 q + b3 q^2, u = (U-400)/50, q = (p-11)/2
    X = np.column_stack([np.ones_like(U), (U - 400) / 50, (p - 11) / 2, ((p - 11) / 2) ** 2])
    y = (dur < BD_FAIL_MS[0]).astype(float)

    def nll(b):
        z = X @ b
        return float(np.sum(np.logaddexp(0, z) - y * z))
    b = minimize(nll, np.zeros(4), method="BFGS").x
    prob = lambda u, pp: float(1 / (1 + np.exp(-(b @ [1, (u - 400) / 50, (pp - 11) / 2, ((pp - 11) / 2) ** 2]))))
    out["logistic_fail_5ms"] = {"coef": [float(v) for v in b], "form": "logit P = b0 + b1 (U-400)/50 + b2 (p-11)/2 + b3 ((p-11)/2)^2",
                                "P_273V_12mPa": prob(273, 12), "P_293V_12mPa": prob(293, 12), "P_320V_12mPa": prob(320, 12),
                                "P_450V_10mPa": prob(450, 10)}
    print("   measured logistic:", {k: round(v, 3) for k, v in out["logistic_fail_5ms"].items() if k.startswith("P_")})
    save({}, {"breakdown": out})


# ---------------------------------------------------------------- scatter
REPEATS = list(range(55105, 55119))


def repeat_envelope(t):
    """Ip(t) of the 14 repeats on the grid t [s], each zero after its own end; and the ends."""
    shots = [load(k) for k in REPEATS]
    M = np.array([np.where(t <= (s.t_end or 0), np.interp(t, *s.signal("Ip")), 0.0) for s in shots])
    return M, np.array([(s.t_end or 0) for s in shots])


def _scatter_job(args):
    lz, sigma, hz, cs, n = args
    P = repeat_params(params().updated(f_imp_sigma=sigma, hazard_base=hz, hazard_lowq=0.0, Lz_peak=lz, C_tau_sigma=cs))
    runs = run_many(repeat_scenario(), n, P, seed=1)
    t = np.arange(0, 0.070, 0.25e-3)
    M = np.array([np.where(t <= (r.t_end if r.t_end else r.t[-1]), np.interp(t, r.t, r.traces["Ip"]), 0.0) for r in runs])
    return (lz, sigma, hz, cs), np.array([r.duration_ms for r in runs]), M, stats(runs)


def scatter_score(d, M, qs, target, Mm, ends, t):
    """Duration quantiles, the burn-through failure fraction, and how much of the time from 5 ms to its end each
    measured repeat spends inside the model's 10-90 % Ip band."""
    model = np.quantile(d, qs)
    p10, p90 = np.percentile(M, 10, axis=0), np.percentile(M, 90, axis=0)
    cover = []
    for row, te in zip(Mm, ends):
        k = (t >= 0.005) & (t <= te)
        if k.sum() > 4:
            cover.append(float(np.mean((row[k] >= p10[k] - 150) & (row[k] <= p90[k] + 150))))
    fail = float(np.mean(d < 10))
    score = float(np.sum(((model - target) / 5.0) ** 2) + ((fail - 0.21) / 0.05) ** 2 + 30 * (1 - np.mean(cover)) ** 2)
    return score, model, fail, cover


def stage_scatter(n=240):          # 240: the failure fraction is too noisy on 60 (README 2026-11-30)
    """Lz_peak (burn-through radiation), f_imp_sigma and hazard_base, with C_tau_sigma from stage plasma, so the
    simulated repeat set matches #55105-#55118: duration quantiles 0.2-0.8, a 15-25 % burn-through failure rate,
    and the measured Ip(t) inside the model's 10-90 % band (since 2026-11-30; before, durations only)."""
    import itertools
    from multiprocessing import Pool
    meas = np.sort(np.array([load(k).duration_ms for k in REPEATS]))
    qs = np.array([0.2, 0.35, 0.5, 0.65, 0.8])
    target = np.quantile(meas, qs)
    t = np.arange(0, 0.070, 0.25e-3)
    Mm, ends = repeat_envelope(t)
    zz = (json.loads(FITTED.read_text())["report"].get("plasma") or {}).get("log_C_tau_by_shot") or {}
    c0 = float(np.std(list(zz.values()))) if zz else params().plasma.C_tau_sigma
    # C_tau_sigma is not refitted here: stage plasma measures it as the spread of the per-shot confinement factors
    grid = list(itertools.product((0.6e-31, 0.8e-31, 1.0e-31, 1.2e-31, 1.5e-31), (0.25, 0.35, 0.5), (0.5, 1.5, 3.0, 5.0), (c0,)))
    with Pool(8) as pool:
        out = pool.map(_scatter_job, [(*g, n) for g in grid])
    best = None
    for (lz, sigma, hz, cs), d, M, st in out:
        score, model, fail, cover = scatter_score(d, M, qs, target, Mm, ends, t)
        print(f"   Lz {lz:.1e} sigma {sigma} hazard {hz} C_tau_sigma {cs:.3f}: quantiles {np.round(model, 1)} "
              f"(meas {np.round(target, 1)}) failures {fail:.2f} inside band {np.mean(cover):.2f} (min {min(cover):.2f}) "
              f"score {score:.1f}")
        if best is None or score < best[0]:
            best = (score, lz, sigma, hz, cs, st, model, fail, cover)
    score, lz, sigma, hz, cs, st, model, fail, cover = best
    save({"f_imp_sigma": sigma, "hazard_base": hz, "hazard_lowq": 0.0, "Lz_peak": lz, "C_tau_sigma": cs},
         {"scatter": {"quantiles": qs.tolist(), "measured_ms": target.tolist(), "model_ms": model.tolist(),
                      "model": st, "failure_fraction": fail, "inside_band_by_shot": dict(zip(REPEATS, cover)),
                      "inside_band_mean": float(np.mean(cover))}})
    print("scatter", best[:5], "failures", fail, "inside band", np.round(cover, 2))


# ---------------------------------------------------------------- termination
def repeat_scenario():
    """The recipe of the repeat set #55105-#55118 (as in stage scatter)."""
    return replace(scenario_of(load(55118), record_ms=75), U_cd=320.0, U_bt=775.0, bank_reach=0.96)


def repeat_params(P):
    """P for the repeat set: its Session's wall inventory when the particle balance is on."""
    return shot_params(P, 55118)


def ip_before_end(r, dt=1e-3):
    return float(np.interp(r.t_end - dt, r.t, r.traces["Ip"])) if r.t_end else None


def _termination_job(args):
    phi_q, w, n = args
    P = repeat_params(params().updated(phi_quench=phi_q, phi_quench_w=w))
    runs = [r for r in run_many(repeat_scenario(), n, P, seed=1) if (r.summary.get("Ip_max_kA") or 0) > 3]
    ends = np.array([(r.t_end if r.t_end else r.t[-1]) * 1e3 for r in runs])
    ipb = np.array([ip_before_end(r) for r in runs if r.t_end])
    reasons = {}
    for r in runs:
        reasons[r.end_reason] = reasons.get(r.end_reason, 0) + 1
    return phi_q, w, ends, ipb, reasons


def measured_repeats():
    """End times [ms] and Ip 1 ms before the end [A] of the repeats that burnt through (Ip above 3 kA)."""
    shots = [s for s in (load(k) for k in REPEATS) if s.t_end and s.signal("Ip")[1].max() > 3e3]
    return (np.array([s.t_end * 1e3 for s in shots]),
            np.array([float(np.interp(s.t_end - 1e-3, *s.signal("Ip"))) for s in shots]))


def stage_termination(n=240):      # 240 copies, as stage scatter (the 0.1 quantile is noisy on 60)
    """phi_quench and phi_quench_w, on the copies that burn through (failures are stage scatter's business):
    end-time quantiles 0.1-0.9 of the 11 repeats above 3 kA (in ms over 2 ms) and their median Ip 1 ms before
    the end (in kA over 0.5 kA)."""
    from multiprocessing import Pool
    import itertools
    qs = np.array([0.1, 0.25, 0.5, 0.75, 0.9])
    em, ipm = measured_repeats()
    target, ip_target = np.quantile(em, qs), float(np.median(ipm)) / 1e3
    grid = list(itertools.product((0.165, 0.17, 0.175, 0.18, 0.185, 0.19), (0.002, 0.004, 0.007, 0.01)))
    with Pool(8) as pool:
        out = pool.map(_termination_job, [(a, b, n) for a, b in grid])
    best = None
    for phi_q, w, ends, ipb, reasons in out:
        model = np.quantile(ends, qs)
        ipmed = float(np.median(ipb)) / 1e3 if len(ipb) else 0.0
        score = float(np.sum(((model - target) / 2.0) ** 2) + ((ipmed - ip_target) / 0.5) ** 2)
        print(f"   phi_q {phi_q} w {w}: end quantiles {np.round(model, 1)} (meas {np.round(target, 1)}), Ip before end "
              f"{ipmed:.2f} kA (meas {ip_target:.2f}), score {score:.1f}, n {len(ends)}")
        if best is None or score < best[0]:
            best = (score, phi_q, w, model, ipmed, reasons)
    score, phi_q, w, model, ipmed, reasons = best
    save({"phi_quench": phi_q, "phi_quench_w": w},
         {"termination": {"phi_quench": phi_q, "phi_quench_w": w, "quantiles": qs.tolist(),
                          "measured_end_ms": target.tolist(), "model_end_ms": model.tolist(),
                          "Ip_before_end_kA_model_median": ipmed, "Ip_before_end_kA_measured_median": ip_target,
                          "end_reasons": reasons}})
    print("termination", phi_q, w, "score", round(score, 2), reasons)


# ---------------------------------------------------------------- joint (position + scatter + termination)
# Round 3 (2026-11-30): stages position, scatter and termination were fitted one after another on fixed grids, each
# holding the others' constants; the repeats then ran 4-7 ms long (kappa_sat 0.3 from position) and three scatter
# constants sat on grid edges. Stage joint fits the seven together on one objective: the position terms (ends with the
# quench off, as stage position, soft instead of hard) plus the scatter and termination scores on ONE Monte Carlo set
# of the repeat recipe (JOINT_COPIES copies in 8 chunks with fixed seeds: common random numbers, so the objective is
# a deterministic function of the constants). Coordinate pattern search in transformed coordinates (log for the positive
# ones): +-one step per constant, a move is kept only if it lowers J by JOINT_MIN_GAIN, steps halve when none does.
# Nelder-Mead was tried first and collapsed onto its start: with 240 copies J still jumps by +-3 between neighbouring
# points (a copy that fails or not), which a simplex reads as curvature.
# 2026-12-02 (Agent A, 0D): with the drawn f_imp kept for the whole shot, the repeat recipe's Ip max spread was 4-10 kA
# (p10-p90) against 6.8-8.6 kA measured, and a third of the copies that burnt through ended on q(a) < 2, which no repeat
# did: the f_imp draw that made the failures also set the flat-top Zeff. The repeat set's failures are fast quenches in
# the ramp-up (1.1-1.8 kA, 4.5-6.5 ms) while its survivors are alike, so the 0D failures are now + hazard_startup
# (gm/plasma.py), the Session failure term fits a factor on it instead of on f_imp (JOINT_FAIL_KNOB), and a
# within-Session spread term (joint_spread_term) joins the objective. A transient f_imp excess (tau_imp_shot) was tried
# first: it makes 15-20 % failures only by denting the survivors' ramp-up (Ip at 20 ms p10 ~4 kA); it stays off (0).
# JOINT_START: start value of a constant whose current value is 0 (off).
JOINT_NAMES = ["kappa_sat", "c_shift", "Lz_peak", "f_imp_sigma", "hazard_base", "phi_quench", "phi_quench_w", "hazard_startup"]
JOINT_LOG = [False, False, True, True, True, False, True, True]
JOINT_STEP = [0.1, 0.1, 0.4, 0.3, 0.5, 0.004, 0.4, 0.4]
JOINT_BOUNDS = [(0.0, 0.8), (0.4, 2.0), (1e-33, 1e-29), (0.05, 1.5), (0.05, 30.0), (0.15, 0.21), (5e-4, 0.03), (0.5, 300.0)]
JOINT_START = {"hazard_startup": 30.0}
JOINT_FAIL_HAZ_W = np.linspace(-3.0, 3.0, 121)   # 0D: log factors of hazard_startup tried per Session (analytic in w)
JOINT_SPREAD_LONG_MS = 10.0      # copies and repeats that burnt through (stage scatter's failure line)
JOINT_SPREAD_TOL_KA = 0.4        # tolerance on each half-width (p50 - p10, p90 - p50) of Ip max and Ip(20 ms)
JOINT_QA2_FREE, JOINT_QA2_TOL = 0.05, 0.05   # share of the burnt-through copies that may end on q(a) < 2 unpenalized
JOINT_COPIES = 240
JOINT1D_NAMES = ["Lz_peak", "f_imp_sigma", "hazard_base"]   # with GM_PLASMA_MODEL=1: what sets burn-through failures (round 4);
                                                           # position and quench constants keep the 0D joint values
JOINT1D_BOUNDS = {"f_imp_sigma": (0.05, 3.0)}               # 1D: the fit's f_imp is lower, failures need a heavier tail
JOINT1D_MAXFEV = 30                                        # 1D: ~3.5 min per evaluation with a new failure key
JOINT1D_FAIL_COPIES, JOINT1D_FAIL_W = 4, np.array([-1.5, -0.75, 0.0, 0.75, 1.5])   # 1D failure term at ~1/3 of the cost
JOINT_MIN_GAIN = 0.3
# Failure term over all Sessions (round 3b). With the repeat set alone (round 3) f_imp_sigma came out 1.23 and every
# Session failed 7-17 % in the model, where measured Sessions range from 0 % (4813, 4815) to 31-43 % (4807, 4808); the
# rates do not follow the Session's wall inventory or confinement factor. So each Session gets its own f_imp factor
# exp(w_s) (an impurity level the Ip/U_loop fits cannot see: f_imp hardly moves U_loop at 200 eV), and the reference
# Session (the repeat set's) has w = 0 by definition, so its failures stay in the repeat-set terms. Shots: every indexed
# shot of a Session whose wall the model knows, with at least JOINT_FAIL_MIN_SHOTS shots, in the regime where failing
# is a burn-through matter (reached U_cd >= 285 V, >= 9 mPa; below, breakdown fails, which the avalanche constants
# decide), simulated with its own request and Session wall, JOINT_FAIL_COPIES copies on a grid of w; failure = no
# plasma or < 10 ms as in stage scatter. Per Session the w that maximizes the Bernoulli likelihood plus a normal prior
# of width f_imp_sigma_session (empirical Bayes: iterated to the spread of the w_s); the term is the deviance.
JOINT_FAIL_U, JOINT_FAIL_P, JOINT_FAIL_MS = 285.0, 9.0, 10.0
JOINT_FAIL_MIN_SHOTS, JOINT_FAIL_COPIES = 5, 8
JOINT_FAIL_W = np.array([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])


def joint_fail_entries():
    """{Session: [index entries]} for the all-Session failure term (see JOINT_FAIL_*), the reference Session left out."""
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    ref = session_map().get(55118)
    by = {}
    for e in idx:
        if (bd_usable(e) and e["shot"] not in probe_shots() and e["U_CD_final"] >= JOINT_FAIL_U
                and e["parameters"]["infrastructure.working_gas"]["pressure_mpa"] >= JOINT_FAIL_P
                and session_known(e["shot"]) and e.get("session_number") != ref):
            by.setdefault(e.get("session_number"), []).append(e)
    return {k: v for k, v in by.items() if len(v) >= JOINT_FAIL_MIN_SHOTS}


def fail_grid():
    """(f_imp log-factor grid, copies) of the all-Session failure term; coarser for the 1D plasma."""
    return (JOINT1D_FAIL_W, JOINT1D_FAIL_COPIES) if model_1d() else (JOINT_FAIL_W, JOINT_FAIL_COPIES)


def _joint_fail_one(args):
    """Failure fraction of one indexed shot at each f_imp factor exp(w), w on JOINT_FAIL_W."""
    from gm.shots import Shot
    P, e = args
    s = Shot(e["shot"], e, {})
    sc, _ = as_run(s, scenario_of(s, record_ms=s.t_cd * 1e3 + 4 + JOINT_FAIL_MS))
    Ps = shot_params(P, e["shot"], impurity=False)
    out = []
    W, ncop = fail_grid()
    for w in W:
        d = np.array([r.duration_ms for r in run_many(sc, ncop, Ps.updated(f_imp=Ps.plasma.f_imp * float(np.exp(w))),
                                                      seed=e["shot"], h=H)])
        out.append(float(np.mean(d < JOINT_FAIL_MS)))
    return out


JOINT_VARIANT = {"name": "2026-12-02"}     # "round3b": stage joint3b, the round-3b objective and constants (reference)


def fail_knob():
    """What the Session failure term's factor multiplies: f_imp (round 3b; the 1D plasma) or, for the 0D plasma since
    2026-12-02, hazard_startup."""
    return "f_imp" if (model_1d() or JOINT_VARIANT["name"] == "round3b") else "hazard_startup"


def _joint_fail_sims(args):
    """One indexed shot with hazard_startup off: per copy, whether it failed anyway (no plasma or < JOINT_FAIL_MS) and
    the time [s] it spent in the hazard window (Ip above 1 kA, within t_hazard_startup of the start). The hazard is
    independent of the plasma state, so the failure probability at any hazard_startup follows exactly from these."""
    from gm.shots import Shot
    P, e = args
    s = Shot(e["shot"], e, {})
    sc, _ = as_run(s, scenario_of(s, record_ms=s.t_cd * 1e3 + 4 + JOINT_FAIL_MS))
    Ps = shot_params(P, e["shot"], impurity=False, hazard=False).updated(hazard_startup=0.0)
    out = []
    for r in run_many(sc, JOINT_FAIL_COPIES, Ps, seed=e["shot"], h=H, per_copy=True):
        fo = r.duration_ms < JOINT_FAIL_MS
        T = 0.0
        if r.t_start is not None:
            ip = r.traces["Ip"]
            k = np.nonzero((r.t >= r.t_start) & (ip > 1000.0))[0]
            if len(k):
                t_hi = min(r.t_start + P.plasma.t_hazard_startup, r.t_end if r.t_end is not None else r.t[-1])
                T = max(t_hi - r.t[k[0]], 0.0)
        out.append((float(fo), T))
    return out


def joint_fail_term(P, pool, by, sims=None):
    """Deviance of the measured failures given each Session's best factor on fail_knob() (with its prior), the factors,
    their spread, and rows (Session, n, measured fraction, model fraction at w_s, w_s). 0D: sims from
    _joint_fail_sims (computed here when None)."""
    keys = sorted(by)
    flat = [(k, e) for k in keys for e in by[k]]
    y = np.array([(0.0 if e["b_plasma"] == 0 else (e["t_plasma_duration"] or 0.0)) < JOINT_FAIL_MS for _, e in flat], float)
    if fail_knob() == "hazard_startup":
        if sims is None:
            sims = pool.map(_joint_fail_sims, [(P, e) for _, e in flat], chunksize=2)
        wf = JOINT_FAIL_HAZ_W
        lam = P.plasma.hazard_startup * np.exp(wf)
        pf = np.clip(np.array([np.mean([fo + (1 - fo) * (1 - np.exp(-lam * T)) for fo, T in row], axis=0) for row in sims]),
                     0.02, 0.98)                                                          # shots x w
    else:
        pr = np.clip(np.array(pool.map(_joint_fail_one, [(P, e) for _, e in flat], chunksize=2)), 0.02, 0.98)
        W = fail_grid()[0]
        wf = np.linspace(W[0], W[-1], 61)
        pf = np.array([np.interp(wf, W, row) for row in pr])                               # shots x fine w
    ll = {}
    for k in keys:
        m = np.array([kk == k for kk, _ in flat])
        p = pf[m]
        ll[k] = (y[m][:, None] * np.log(p) + (1 - y[m][:, None]) * np.log(1 - p)).sum(axis=0)
    sig = 0.5
    em = fail_knob() == "hazard_startup"
    for _ in range(50 if em else 20):                                                      # empirical Bayes on the spread
        w = {k: float(wf[np.argmax(ll[k] - 0.5 * (wf / sig) ** 2)]) for k in keys}
        if em:
            # 0D hazard_startup (2026-12-02): EM on the grid, sig^2 = mean over Sessions of the posterior E[w^2]. The
            # older update (rms of the posterior modes, kept for f_imp) ignores the posterior width; with the weaker
            # hazard knob (se of w ~0.4-0.8 per Session) it collapsed to the 0.1 floor, every Session factor ~0 and
            # every Session failing ~27 % where 0-43 % were measured (first run of the spread objective)
            e2 = []
            for k in keys:
                lp = ll[k] - 0.5 * (wf / sig) ** 2
                q = np.exp(lp - lp.max())
                e2.append(float(np.sum(q * wf ** 2) / np.sum(q)))
            sig_new = float(np.clip(np.sqrt(np.mean(e2)), 0.1, 1.5))
        else:
            sig_new = float(np.clip(np.sqrt(np.mean([v ** 2 for v in w.values()])), 0.1, 1.5))
        if abs(sig_new - sig) < 1e-3:
            break
        sig = sig_new
    J, rows = 0.0, []
    for k in keys:
        m = np.array([kk == k for kk, _ in flat])
        n, f = int(m.sum()), float(y[m].mean())
        L_sat = n * ((f * np.log(f) if f > 0 else 0.0) + ((1 - f) * np.log(1 - f) if f < 1 else 0.0))
        i = int(np.argmin(np.abs(wf - w[k])))
        J += 2 * (L_sat - ll[k][i]) + (w[k] / sig) ** 2
        pm = float(np.mean(pf[m][:, i]))
        rows.append([k, n, round(f, 3), round(pm, 3), round(w[k], 2)])
    return float(J), rows, w, sig


def _joint_mc(args):
    P, seed, n, per_copy = args      # per_copy: 0D stage joint since 2026-12-02 (set in the main process: JOINT_VARIANT
    runs = run_many(repeat_scenario(), n, P, seed=seed, per_copy=per_copy)   # is not seen by the pool's workers)
    t = np.arange(0, 0.070, 0.25e-3)
    d = np.array([r.duration_ms for r in runs])
    M = np.array([np.where(t <= (r.t_end if r.t_end else r.t[-1]), np.interp(t, r.t, r.traces["Ip"]), 0.0) for r in runs])
    big = [r for r in runs if (r.summary.get("Ip_max_kA") or 0) > 3]
    ends = np.array([(r.t_end if r.t_end else r.t[-1]) * 1e3 for r in big])
    ipb = np.array([ip_before_end(r) for r in big if r.t_end])
    reasons = {}
    for r in runs:
        reasons[r.end_reason] = reasons.get(r.end_reason, 0) + 1
    qa2 = np.array([r.end_reason.startswith("q(a)") for r in runs])
    return d, M, ends, ipb, reasons, qa2


def spread_widths(d, M, t):
    """p10, p50, p90 [kA] of Ip max and of Ip at 20 ms over the copies (or repeats) that burnt through."""
    k = d >= JOINT_SPREAD_LONG_MS
    i20 = int(np.argmin(np.abs(t - 0.020)))
    if k.sum() < 3:
        return None
    return {"Ip_max_kA": np.percentile(M[k].max(axis=1) / 1e3, [10, 50, 90]).round(3).tolist(),
            "Ip_20ms_kA": np.percentile(M[k, i20] / 1e3, [10, 50, 90]).round(3).tolist()}


def joint_spread_term(d, M, qa2, data):
    """Within-Session spread (2026-12-02): the half-widths p50 - p10 and p90 - p50 of Ip max and Ip(20 ms) over the
    copies that burnt through against the measured repeats' (JOINT_SPREAD_TOL_KA each; the level is not scored here,
    the Session's confinement sets it), plus the share of those copies ending on q(a) < 2 above JOINT_QA2_FREE."""
    mod = spread_widths(d, M, data["t"])
    meas = data["spread_meas"]
    if mod is None:
        return 100.0, mod, 0.0
    J = 0.0
    for key in ("Ip_max_kA", "Ip_20ms_kA"):
        (a10, a50, a90), (b10, b50, b90) = mod[key], meas[key]
        J += (((a50 - a10) - (b50 - b10)) / JOINT_SPREAD_TOL_KA) ** 2 + (((a90 - a50) - (b90 - b50)) / JOINT_SPREAD_TOL_KA) ** 2
    k = d >= JOINT_SPREAD_LONG_MS
    f_qa2 = float(np.mean(qa2[k])) if k.any() else 0.0
    J += (max(f_qa2 - JOINT_QA2_FREE, 0.0) / JOINT_QA2_TOL) ** 2
    return float(J), mod, f_qa2


def joint_terms(P, pool, data):
    """Position, scatter and termination scores of constants P (repeat_params applied inside)."""
    pos, meas_pos, nu = data["pos_shots"], data["pos_meas"], data["nu"]
    e = np.array(pool.map(_end_one, [(shot_params(P, n, impurity=fail_knob() == "f_imp"), n) for n in pos], chunksize=1))
    d = (e - meas_pos) * 1e3
    rms_u = float(np.sqrt(np.mean(d[:nu] ** 2)))
    J_pos = (max(rms_u - 2.0, 0) / 0.5) ** 2 + (d[nu] / 2) ** 2 + (d[nu + 2] / 3) ** 2 + (min(d[nu + 1] + 1, 0) / 3) ** 2
    Pr = repeat_params(P)
    per = JOINT_COPIES // 8
    pc = not (model_1d() or JOINT_VARIANT["name"] == "round3b")
    out = pool.map(_joint_mc, [(Pr, 1000 + j, per, pc) for j in range(8)], chunksize=1)
    dd = np.concatenate([o[0] for o in out])
    M = np.concatenate([o[1] for o in out])
    ends = np.concatenate([o[2] for o in out])
    ipb = np.concatenate([o[3] for o in out])
    reasons = {}
    for o in out:
        for k, v in o[4].items():
            reasons[k] = reasons.get(k, 0) + v
    qa2 = np.concatenate([o[5] for o in out])
    J_sp, spread_mod, f_qa2 = joint_spread_term(dd, M, qa2, data)
    if model_1d() or JOINT_VARIANT["name"] == "round3b":   # 1D (round 4c, retired in round 5) and joint3b: old objective
        J_sp = 0.0
    J_sc, model_q, fail, cover = scatter_score(dd, M, data["qs"], data["target"], data["Mm"], data["ends_m"], data["t"])
    model_e = np.quantile(ends, data["qs_t"]) if len(ends) else np.full(len(data["qs_t"]), 0.0)
    ipmed = float(np.median(ipb)) / 1e3 if len(ipb) else 0.0
    J_t = float(np.sum(((model_e - data["target_t"]) / 2.0) ** 2) + ((ipmed - data["ip_target"]) / 0.5) ** 2)
    J_f, fail_rows = 0.0, []
    if data.get("fail_by"):
        # position: no effect within 10 ms. Relative precision: before 2026-12-01 this rounded to 8 decimals, which maps
        # every Lz_peak (~1e-31) to 0, so Lz_peak moves reused a stale failure term (README round 4c)
        key = tuple(float("%.6g" % getattr(P.plasma, k)) for k in ("Lz_peak", "f_imp_sigma", "hazard_base", "tau_imp_shot"))
        if fail_knob() == "hazard_startup":             # 0D: the simulations do not depend on hazard_startup
            if key not in data["fail_cache"]:
                flat = [e for k in sorted(data["fail_by"]) for e in data["fail_by"][k]]
                data["fail_cache"][key] = pool.map(_joint_fail_sims, [(P, e) for e in flat], chunksize=2)
            J_f, fail_rows, w_s, sig_s = joint_fail_term(P, pool, data["fail_by"], sims=data["fail_cache"][key])
        else:
            if key not in data["fail_cache"]:
                data["fail_cache"][key] = joint_fail_term(P, pool, data["fail_by"])
            J_f, fail_rows, w_s, sig_s = data["fail_cache"][key]
    return {"J": J_pos + J_sc + J_t + J_f + J_sp, "J_pos": J_pos, "J_scatter": J_sc, "J_termination": J_t, "J_fail_sessions": J_f,
            "J_spread": J_sp, "spread_model": spread_mod, "spread_measured": data["spread_meas"], "qa2_end_fraction": f_qa2,
            "fail_by_session": fail_rows, "session_log_f_imp": ({str(k): v for k, v in w_s.items()} if data.get("fail_by") else {}),
            "f_imp_sigma_session": (sig_s if data.get("fail_by") else None), "fail_knob": fail_knob(),
            "unstabilized_rms_ms": rms_u, "end_minus_measured_55094_54785_55039_ms": np.round(d[nu:], 2).tolist(),
            "duration_quantiles_ms": np.round(model_q, 2).tolist(), "failure_fraction": fail,
            "inside_band_mean": float(np.mean(cover)), "end_quantiles_ms": np.round(model_e, 2).tolist(),
            "Ip_before_end_kA": ipmed, "end_reasons": reasons}


def stage_joint(maxfev=240):
    """kappa_sat, c_shift, Lz_peak, f_imp_sigma, hazard_base, phi_quench, phi_quench_w together (see the note above);
    kappa_iron and g_radial_mT stay at stage position's values. Reports the terms before and after.
    With GM_PLASMA_MODEL=1: the 1D plasma, only JOINT1D_NAMES, saved to gm/fitted_1d.json."""
    from multiprocessing import Pool
    P0 = params().updated(hazard_lowq=0.0)
    one_d = model_1d()
    names = JOINT_NAMES[:7] if JOINT_VARIANT["name"] == "round3b" else JOINT_NAMES      # joint3b: without hazard_startup
    sel = [JOINT_NAMES.index(k) for k in (JOINT1D_NAMES if one_d else names)]
    NAMES = [JOINT_NAMES[i] for i in sel]
    LOG = [JOINT_LOG[i] for i in sel]
    STEP = [JOINT_STEP[i] for i in sel]
    BOUNDS = [JOINT1D_BOUNDS.get(JOINT_NAMES[i], JOINT_BOUNDS[i]) if one_d else JOINT_BOUNDS[i] for i in sel]
    if one_d:
        maxfev = min(maxfev, JOINT1D_MAXFEV)
    pos = list(UNSTABILIZED) + [55094, *HIGH_CURRENT]
    t = np.arange(0, 0.070, 0.25e-3)
    Mm, ends_m = repeat_envelope(t)
    qs = np.array([0.2, 0.35, 0.5, 0.65, 0.8])
    qs_t = np.array([0.1, 0.25, 0.5, 0.75, 0.9])
    em, ipm = measured_repeats()
    data = {"pos_shots": pos, "pos_meas": np.array([load(n).t_end for n in pos]), "nu": len(UNSTABILIZED),
            "qs": qs, "target": np.quantile(np.sort([load(k).duration_ms for k in REPEATS]), qs), "Mm": Mm,
            "ends_m": ends_m, "t": t, "qs_t": qs_t, "target_t": np.quantile(em, qs_t), "ip_target": float(np.median(ipm)) / 1e3,
            "fail_by": joint_fail_entries(), "fail_cache": {},
            "spread_meas": spread_widths(np.array([load(k).duration_ms for k in REPEATS]), Mm, t)}
    print("joint: failure term over", len(data["fail_by"]), "Sessions,", sum(len(v) for v in data["fail_by"].values()), "shots")

    def to_x(vals):
        return np.array([np.log(v) if lg else v for v, lg in zip(vals, LOG)])

    def from_x(x):
        v = [float(np.exp(a)) if lg else float(a) for a, lg in zip(x, LOG)]
        return [min(max(a, lo), hi) for a, (lo, hi) in zip(v, BOUNDS)]

    log, cache = [], {}
    with Pool(8) as pool:
        def J(x):
            vals = from_x(x)
            key = tuple(np.round(to_x(vals), 6))
            if key not in cache:
                r = joint_terms(P0.updated(**dict(zip(NAMES, vals))), pool, data)
                cache[key] = r["J"]
                log.append((r["J"], vals, r["J_pos"], r["J_scatter"], r["J_termination"]))
                print(f"   J {r['J']:7.2f} (pos {r['J_pos']:.2f} scatter {r['J_scatter']:.2f} term {r['J_termination']:.2f} "
                      f"fail {r['J_fail_sessions']:.2f} spread {r['J_spread']:.2f}; failures {r['failure_fraction']:.3f} "
                      f"q<2 {r['qa2_end_fraction']:.3f} {r['spread_model']})",
                      dict(zip(NAMES, [float('%.4g' % v) for v in vals])), flush=True)
            return cache[key]
        x = to_x([getattr(P0.plasma, k) or JOINT_START.get(k, 0.0) for k in NAMES])
        before = joint_terms(P0, pool, data)
        best = J(x)
        step = np.array(STEP, float)
        while len(log) < maxfev and np.any(step >= np.array(STEP) / 8):
            moved = False
            for i in range(len(x)):
                if step[i] < STEP[i] / 8:
                    continue
                for sgn in (+1, -1):
                    xt = x.copy()
                    xt[i] += sgn * step[i]
                    xt = to_x(from_x(xt))                      # clipped to the bounds
                    if np.allclose(xt, x):
                        continue
                    f = J(xt)
                    if f < best - JOINT_MIN_GAIN:
                        x, best, moved = xt, f, True
                        break
                if len(log) >= maxfev:
                    break
            if not moved:
                step /= 2
        vals = from_x(x)
        after = joint_terms(P0.updated(**dict(zip(NAMES, vals))), pool, data)
        r = type("R", (), {"success": bool(np.all(step < np.array(STEP) / 8))})()
    meas = {"duration_quantiles_ms": data["target"].round(2).tolist(), "end_quantiles_ms": data["target_t"].round(2).tolist(),
            "Ip_before_end_kA": data["ip_target"], "failure_fraction": 0.21}
    if fail_knob() == "f_imp":
        extra = {"f_imp_sigma_session": after["f_imp_sigma_session"]}
        sess = {"session_log_f_imp": after["session_log_f_imp"]}
    else:                            # 0D since 2026-12-02: the Session factors act on hazard_startup, none on f_imp
        extra = {"f_imp_sigma_session": 0.0, "hazard_startup_sigma_session": after["f_imp_sigma_session"]}
        sess = {"session_log_f_imp": {}, "session_log_hazard_startup": after["session_log_f_imp"]}
    (save_1d if one_d else save)(dict(zip(NAMES, vals)) | {"hazard_lowq": 0.0} | extra,
         {"reference_session": session_map().get(55118),
          "joint": sess | {"fail_knob": fail_knob(), "fail_by_session_note":
                    f"Session, shots, measured failure fraction (< 10 ms), model at the Session's {fail_knob()} factor, "
                    "log factor (in before/after: session_log_f_imp holds the factors on fail_knob)",
                    "names": NAMES, "values": vals, "before": before, "after": after, "measured": meas,
                    "evaluations": len(log), "copies": JOINT_COPIES, "converged": bool(r.success)}})
    print("joint", dict(zip(NAMES, [float('%.4g' % v) for v in vals])), f"J {before['J']:.2f} -> {after['J']:.2f}")
    for k in ("J_pos", "J_scatter", "J_termination", "J_fail_sessions", "J_spread", "fail_by_session", "unstabilized_rms_ms",
              "end_minus_measured_55094_54785_55039_ms", "duration_quantiles_ms", "failure_fraction", "inside_band_mean",
              "end_quantiles_ms", "Ip_before_end_kA", "spread_model", "spread_measured", "qa2_end_fraction"):
        print(f"   {k}: {before[k]} -> {after[k]}", f"(measured {meas[k]})" if k in meas else "")


def stage_joint3b():
    """Stage joint with the round-3b objective and constants (Session factors on f_imp, no hazard_startup, no spread
    term): the rerun after the round-4c cache-key fix (2026-12-01/02, Agent A), kept as the reference for stage joint."""
    JOINT_VARIANT["name"] = "round3b"
    try:
        stage_joint()
    finally:
        JOINT_VARIANT["name"] = "2026-12-02"


# ---- stage plasma1d (round 4): the 1D plasma's constants on the stage-plasma shots -----------------------------------
PLASMA1D_NAMES = ["C_tau", "q_exp", "f_imp", "chi_shape", "sigma_en"]   # sigma_en: step 2b (2026-12-01), en_model 1
PLASMA1D_LOG = [True, False, True, False, True]
PLASMA1D_BOUNDS = [(0.5, 60.0), (-0.5, 2.0), (0.01, 2.0), (0.0, 8.0), (1e-21, 3e-19)]
PLASMA1D_TE_EDGE = 8.0     # eV, held at the ball-pen probe value at the GOLEM limiter in H2, 8 +- 3 eV (Dimitrova 2024,
                           # docs/research/small-tokamaks.md); 3 eV until round 4c. Fitted free it ran to its 0.3 eV bound
                           # and 75 of 181 validation shots collapsed in burn-through (README 2026-11-30 round 4)


def _plasma1d_one(args):
    """Ip and U_loop residuals of one shot (start to t_end - 1 ms, terminations off), with its Session's confinement
    factor; rows: Ip rms ramp (first 20 ms) / after, U rms ramp / all."""
    P, n = args
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    res = run(sc, shot_params(P, n), h=H, overrides=NO_END)
    t = res.t
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = plasma_start(s), s.t_end - 1e-3
    k = (t >= t0) & (t <= t1)
    e_ip = (res.traces["Ip"][k] - np.interp(t[k], tp, ip)) / 1e3
    e_u = res.traces["U_loop"][k] - np.interp(t[k], tu, u)
    ramp = t[k] <= t0 + 0.02
    nn = max(k.sum() // 20, 1)
    r = np.concatenate([e_ip[::20] / np.sqrt(nn), e_u[::20] / np.sqrt(nn)])
    rms = lambda e, m: round(float(np.sqrt(np.mean(e[m] ** 2))), 3) if m.any() else None
    return r, (n, rms(e_ip, ramp), rms(e_ip, ~ramp), rms(e_u, ramp), rms(e_u, np.ones_like(ramp)))


def stage_plasma1d():
    """Fit the 1D plasma (gm/plasma1d.py) on PLASMA_SHOTS: C_tau, q_exp, f_imp, chi_shape with eta at Spitzer
    (eta_mult 1) and T(a) held at PLASMA1D_TE_EDGE. The 0D constants (gm/fitted.json) and the Session factors stay as they are; the result goes to
    gm/fitted_1d.json. The same residual on the 0D model (its own li0, tau_li) is in the report for comparison."""
    from multiprocessing import Pool
    P0 = params().updated(plasma_model=1, eta_mult=1.0, Te_edge=PLASMA1D_TE_EDGE)
    shots = list(PLASMA_SHOTS)
    lo = [np.log(b[0]) if lg else b[0] for b, lg in zip(PLASMA1D_BOUNDS, PLASMA1D_LOG)]
    hi = [np.log(b[1]) if lg else b[1] for b, lg in zip(PLASMA1D_BOUNDS, PLASMA1D_LOG)]
    x0 = [np.log(getattr(P0.plasma, k)) if lg else getattr(P0.plasma, k) for k, lg in zip(PLASMA1D_NAMES, PLASMA1D_LOG)]
    x0 = np.clip(x0, np.array(lo) + 1e-6, np.array(hi) - 1e-6)

    def P_of(x):
        return P0.updated(**{k: float(np.exp(v)) if lg else float(v) for k, v, lg in zip(PLASMA1D_NAMES, x, PLASMA1D_LOG)})

    with Pool(8) as pool:
        f = lambda x: np.concatenate([r for r, _ in pool.map(_plasma1d_one, [(P_of(x), n) for n in shots])])
        r = least_squares(f, x0, bounds=(lo, hi), diff_step=0.03, max_nfev=60)
        rows = [row for _, row in pool.map(_plasma1d_one, [(P_of(r.x), n) for n in shots])]
        rows0 = [row for _, row in pool.map(_plasma1d_one, [(params_0d(), n) for n in shots])]      # round 5: was the 1D overlay with plasma_model 0
    vals = {k: float(np.exp(v)) if lg else float(v) for k, v, lg in zip(PLASMA1D_NAMES, r.x, PLASMA1D_LOG)}
    vals["eta_mult"] = 1.0
    vals["Te_edge"] = PLASMA1D_TE_EDGE
    med = lambda rr, i: float(np.median([x[i] for x in rr if x[i] is not None]))
    report = {"plasma1d": {"shots": shots, "cost": float(r.cost), "cost_0d": float(0.5 * np.sum(np.concatenate(
        [_plasma1d_one((params_0d(), n))[0] for n in shots]) ** 2)),
        "rows": "shot, Ip rms ramp (20 ms) [kA], Ip rms after [kA], U rms ramp [V], U rms all [V]",
        "per_shot": rows, "per_shot_0d": rows0,
        "median_1d": [med(rows, i) for i in range(1, 5)], "median_0d": [med(rows0, i) for i in range(1, 5)],
        "covariance": covariance(r, len(PLASMA1D_NAMES), PLASMA1D_NAMES)}}
    save_1d(vals, report)
    print(json.dumps({"values": vals, "median_1d": report["plasma1d"]["median_1d"],
                      "median_0d": report["plasma1d"]["median_0d"], "cost": r.cost}, indent=1))


# ---- stage wallgas (round 5): the wall-conditioning failures ------------------------------------------------------
# The short shots of the cached Conductor data fall in three groups (README round 5, docs/research/design-takeaways.md):
#   density limit (9 of 26): ne_lav climbs to 3-5e18, U_loop rises to 9-12 V, Ip rolls over at 0.6-2.4 kA, n/n_G 0.3-1;
#       every one is shot 1-3 of its Session (4780, 4785, 4806, 4808): the gas the wall took up between Sessions;
#   fast quench (15 of 26): Ip ramps to 1.1-2.8 kA at 3-6 ms with normal density, q(a) 5.6-14 and 3.5-6.8 V, then
#       falls in < 0.3 ms; Session rank 1-20, no wall signature (not modelled here: hazard_base);
#   weak drive (2 of 26): U_cd 273-301 V, Ip < 0.5 kA.
# The first shots of a Session also carry more gas when they survive (#54887 4.0e18 -> 2.5 -> 1.9 -> 1.6e18). Model: the
# wall gas inventory of shot k is the Session's (stage density) x (1 + (inv_first - 1) exp(-(k - 1) / inv_kc)), and the
# wall gas brings wall_O_ratio impurity atoms per hydrogen atom (water), which radiate with the non-coronal Lz table.
# Fitted on the first WALLGAS_RANK usable shots of every Session with interferometry: ne_lav from 1 ms after the measured
# start to the measured end (or start + WALLGAS_MS), ends on, plus the plasma duration (failed shots) or a penalty
# for ending early (shots that lasted). Sessions without a stage-density inventory get a free log factor (prior sd
# DENS_Q_PRIOR around the median).
WALLGAS_NAMES = ["inv_first", "inv_kc", "wall_O_ratio"]
WALLGAS_LO, WALLGAS_HI = [1.0, 0.3, 0.0], [40.0, 6.0, 1.0]
WALLGAS_RANK, WALLGAS_MS, WALLGAS_END_MS = 4, 12.0, 2.0
WALLGAS_NG_FAIL = 0.2        # a short shot counts as a density-limit failure (end time fitted) at or above this measured
                             # n/n_G at its Ip peak (the 9 are 0.34-1.03, the fast quenches 0.02-0.18); below, a fast
                             # quench: only an earlier model end is penalized


def measured_greenwald_fraction(s):
    """Measured ne_lav / n_G at the Ip peak within the first 12 ms of the plasma."""
    tp, ip = s.signal("Ip")
    t0 = plasma_start(s)
    k = (tp >= t0) & (tp <= min(s.t_end, t0 + 12e-3))
    if not k.any():
        return 0.0
    i = int(np.argmax(ip[k]))
    nG = max(ip[k][i], 1.0) / 1e6 / (np.pi * 0.085 ** 2) * 1e20
    return float(measured_ne(s.number, tp[k][i])) / nG


def wallgas_shots():
    idx = json.loads((Path(__file__).with_name("data") / "conductor_index.json").read_text())
    rk = session_rank()
    d = Path(__file__).with_name("data")
    return [e["shot"] for e in sorted(idx, key=lambda e: e["shot"])
            if bd_usable(e) and e["shot"] not in probe_shots() and e["b_plasma"] == 1 and rk.get(e["shot"], 99) <= WALLGAS_RANK and e["U_CD_final"] >= 300
            and (d / "ne" / f"{e['shot']}.csv").exists() and (d / f"{e['shot']}.npz").exists()]


def _wallgas_one(args):
    """ne residual over the measured plasma (model 0 after its end) and the duration residual of one shot."""
    P, n, z = args
    s = load(n)
    meas_ms = s.duration_ms
    sc, _ = as_run(s, scenario_of(s, record_ms=s.t_cd * 1e3 + 6 + WALLGAS_MS))
    Ps = shot_params(P, n, wallgas=False)
    if z is not None:
        Ps = Ps.updated(wall_inventory=Ps.plasma.wall_inventory * float(np.exp(z)))
    r = run(sc, Ps, h=H)
    t0 = plasma_start(s)
    t = np.arange(t0 + 1e-3, min(s.t_end, t0 + WALLGAS_MS * 1e-3) - 0.5e-3, 0.5e-3)
    m = measured_ne(n, t)
    ne = np.where(t <= (r.t_end if r.t_end else 1.0), np.interp(t, r.t, r.traces["ne"]), 0.0)
    e = (ne - m) / (DENS_ABS + DENS_REL * np.abs(m))
    dur = min(r.duration_ms, WALLGAS_MS)
    dens_fail = meas_ms < 10 and measured_greenwald_fraction(s) >= WALLGAS_NG_FAIL
    e_end = (dur - meas_ms) / WALLGAS_END_MS if dens_fail else min(dur - min(meas_ms, WALLGAS_MS), 0.0) / WALLGAS_END_MS
    row = (n, session_rank().get(n), round(meas_ms, 1), round(r.duration_ms, 1), (r.end_reason or "")[:24],
           round(float(np.max(m)) / 1e18, 2) if len(m) else None, round(float(np.max(ne)) / 1e18, 2) if len(ne) else None)
    return np.concatenate([e / np.sqrt(max(len(e), 1) / 10), [e_end]]), row


WALLGAS_GRID = {"inv_first": [1.0, 1.25, 1.5, 2.0, 3.0], "inv_kc": [0.25, 0.5, 1.0, 2.0],   # 2026-12-01: below the
                "wall_O_ratio": [0.0, 0.015, 0.03, 0.06, 0.1, 0.15, 0.2]}                       # round-5 edges (1.5, 0.5);
# 0.15 and 0.2 added 2026-12-01 (Agent B): with chi_norm the first loop pass landed on 0.1, and a probe beyond the grid
# (inv_kc 4, wall_O_ratio 0.15-0.3, not saved) found 339.4 at (2, 1, 0.15) against 351.4 at (2, 2, 0.1), 359.7 at 0.2
WALLGAS_Z = [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]     # log wall-gas factors tried for a Session without an inventory


def stage_wallgas():
    """inv_first, inv_kc, wall_O_ratio on wallgas_shots() by a grid search (the end times make the cost step-like: a
    least_squares start at (3, 1, 0.1) ended above the cost of the model without them). Each Session stage density does
    not know gets the best log factor on WALLGAS_Z (prior sd DENS_Q_PRIOR). 1D plasma (GM_PLASMA_MODEL=1), saved to
    gm/fitted_1d.json."""
    import itertools
    from multiprocessing import Pool
    P0 = params()
    shots = wallgas_shots()
    sm = session_map()
    unknown = sorted({sm.get(n) for n in shots if sm.get(n) not in session_inventory()}, key=str)
    known = [n for n in shots if sm.get(n) not in unknown]
    print("wallgas:", len(shots), "shots;", "Sessions without an inventory:", unknown, flush=True)
    cost = lambda r: float(0.5 * np.sum(r ** 2))

    def evaluate(pool, vals):
        P = P0.updated(**vals)
        jobs = [(P, n, None) for n in known] + [(P, n, z) for z in WALLGAS_Z for n in shots if sm.get(n) in unknown]
        out = pool.map(_wallgas_one, jobs, chunksize=1)
        J = sum(cost(r) for r, _ in out[:len(known)])
        rows = {row[0]: row for _, row in out[:len(known)]}
        zs = {}
        rest = out[len(known):]
        un = [n for n in shots if sm.get(n) in unknown]
        for ses in unknown:
            best = None
            for iz, z in enumerate(WALLGAS_Z):
                block = [rest[iz * len(un) + m] for m, n in enumerate(un) if sm.get(n) == ses]
                c = sum(cost(r) for r, _ in block) + 0.5 * (z / DENS_Q_PRIOR) ** 2
                if best is None or c < best[0]:
                    best = (c, z, block)
            J += best[0]
            zs[str(ses)] = best[1]
            rows.update({row[0]: row for _, row in best[2]})
        return J, zs, [rows[n] for n in shots]

    grid = [dict(zip(WALLGAS_GRID, v)) for v in itertools.product(*WALLGAS_GRID.values())]
    grid = [g for g in grid if not (g["inv_first"] == 1.0 and g["inv_kc"] != 1.0)]          # inv_kc is moot at 1
    table = []
    with Pool(8) as pool:
        for g in grid:
            J, zs, rows = evaluate(pool, g)
            table.append((J, g, zs, rows))
            print(f"   J {J:8.2f}", g, zs, flush=True)
    table.sort(key=lambda x: x[0])
    J, vals, zs, rows = table[0]
    off = next(x for x in table if x[1]["inv_first"] == 1.0 and x[1]["wall_O_ratio"] == 0.0)
    report = {"wallgas": {"shots": shots, "cost": J, "cost_off": off[0], "session_log_wallgas": zs,
                          "grid": WALLGAS_GRID, "best10": [[round(x[0], 2), x[1]] for x in table[:10]],
                          "rows": "shot, Session rank, measured duration [ms], model duration [ms], model end, "
                                  "max ne_lav measured / model [1e18]",
                          "per_shot": rows, "per_shot_off": off[3]}}
    save_1d(vals, report)
    print(json.dumps({"values": vals, "cost": J, "cost_off": off[0], "session_log_wallgas": zs,
                      "best10": report["wallgas"]["best10"]}, indent=1))
    for a, b in zip(off[3], rows):
        print("  ", b, " | off:", a[3], a[4], a[6])


# ---- stage session1d (2026-12-01, design-takeaways sec. 6 step 1): the Session values in 1D ------------------------
# Until now the 1D model borrowed the 0D model's Session wall inventories (stage density) and confinement factors
# (stage plasma). Given the shared constants the Sessions are independent, so each is fitted on its own: alternately its
# wall inventory against the interferometry of its density_shots() (stage density's residual, ends off) and its log
# C_tau factor against Ip and U_loop of its plasma_fit_shots() (stage plasma's residual without the start term), with
# the first-shot factor (inv_first, inv_kc) applied. Priors as stages density and plasma: log inventory sd DENS_Q_PRIOR
# about the 0D median, factor Z_PRIOR.
SESSION1D_ROUNDS = 2


def _session_P(P, n, inv, z):
    """P for shot n with a candidate Session inventory [1e18] and log confinement factor (the first-shot factor kept)."""
    return P.updated(wall_inventory=inv * first_shot_factor(P, n), C_tau=P.plasma.C_tau * float(np.exp(z)))


def _s1d_ne(P, n):
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    r = run(sc, P, h=H, overrides=NO_END)
    t = np.arange(plasma_start(s) + 1e-3, s.t_end - 1e-3, 0.5e-3)
    m = measured_ne(n, t)
    e = (np.interp(t, r.t, r.traces["ne"]) - m) / (DENS_ABS + DENS_REL * np.abs(m))
    return e / np.sqrt(max(len(e), 1) / 20)


def _s1d_ipu(P, n):
    s = load(n)
    sc, _ = as_run(s, scenario_of(s))
    r = run(sc, P, h=H, overrides=NO_END)
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    t0, t1 = plasma_start(s), s.t_end - 1e-3
    k = (r.t >= t0) & (r.t <= t1)
    e_ip = (r.traces["Ip"][k] - np.interp(r.t[k], tp, ip)) / 1e3
    e_u = r.traces["U_loop"][k] - np.interp(r.t[k], tu, u)
    nn = max(k.sum() // 20, 1)
    return np.concatenate([e_ip[::20], e_u[::20]]) / np.sqrt(nn)


def _session1d_fit(args):
    """Fit one Session: (key, ne shots, Ip/U shots, P, start inventory, start factor, prior log inventory)."""
    key, ne_shots, pu_shots, P, inv0, z0, lq_prior = args
    lq, z = float(np.log(inv0)), float(z0)
    c = lambda r: float(0.5 * np.sum(r ** 2))
    f_ne = lambda x, zz: np.concatenate([_s1d_ne(_session_P(P, n, float(np.exp(x[0])), zz), n) for n in ne_shots]
                                        + [[(x[0] - lq_prior) / DENS_Q_PRIOR]])
    f_pu = lambda x, ll: np.concatenate([_s1d_ipu(_session_P(P, n, float(np.exp(ll)), x[0]), n) for n in pu_shots]
                                        + [[x[0] / Z_PRIOR * 0.3]])
    ne_start = c(f_ne([lq], z)) if ne_shots else None
    pu_start = c(f_pu([z], lq)) if pu_shots else None
    for _ in range(SESSION1D_ROUNDS):
        if ne_shots:
            lq = float(least_squares(lambda x: f_ne(x, z), [lq], bounds=([-6.0], [4.0]), diff_step=0.05, max_nfev=12).x[0])
        if pu_shots:
            z = float(least_squares(lambda x: f_pu(x, lq), [z], bounds=([-1.5], [1.5]), diff_step=0.05, max_nfev=12).x[0])
    return {"session": key, "inv": float(np.exp(lq)), "z": z if pu_shots else None, "n_ne": len(ne_shots), "n_ipu": len(pu_shots),
            "ne_cost": [ne_start, c(f_ne([lq], z)) if ne_shots else None],
            "ipu_cost": [pu_start, c(f_pu([z], lq)) if pu_shots else None]}


def stage_session1d():
    """The Session wall inventories and confinement factors of the 1D plasma (GM_PLASMA_MODEL=1); see above.
    Saved to gm/fitted_1d.json (report session1d), which shot_params then uses in 1D."""
    from multiprocessing import Pool
    assert model_1d(), "stage session1d needs GM_PLASMA_MODEL=1"
    P = params()
    sm = session_map()
    ne_by, pu_by = {}, {}
    for n in density_shots():
        ne_by.setdefault(sm.get(n), []).append(n)
    for n in plasma_fit_shots(P):
        pu_by.setdefault(sm.get(n), []).append(n)
    keys = sorted((set(ne_by) | set(pu_by)) - {None}, key=str)
    inv0, conf0 = session_inventory(), session_confinement()
    lq_prior = float(np.log(params_0d().plasma.wall_inventory))
    jobs = [(k, ne_by.get(k, []), pu_by.get(k, []), P, inv0.get(k, float(np.exp(lq_prior))), conf0.get(k, 0.0), lq_prior)
            for k in keys]
    with Pool(8) as pool:
        out = pool.map(_session1d_fit, jobs, chunksize=1)
    inv = {str(o["session"]): round(o["inv"], 3) for o in out if o["n_ne"]}
    conf = {str(o["session"]): round(o["z"], 3) for o in out if o["z"] is not None}
    tot = lambda key, i: float(sum(o[key][i] for o in out if o[key][i] is not None))
    report = {"session1d": {"session_wall_inventory_1e18": inv, "log_C_tau_by_session": conf,
                            "inventory_0d": {str(k): v for k, v in inv0.items()}, "log_C_tau_0d": {str(k): v for k, v in conf0.items()},
                            "per_session": out, "ne_cost": [tot("ne_cost", 0), tot("ne_cost", 1)],
                            "ipu_cost": [tot("ipu_cost", 0), tot("ipu_cost", 1)],
                            "note": "alternating per-Session fits (SESSION1D_ROUNDS); costs [start (0D Session values), end]"}}
    save_1d({}, report)
    print(f"session1d: ne cost {report['session1d']['ne_cost'][0]:.2f} -> {report['session1d']['ne_cost'][1]:.2f}, "
          f"Ip/U cost {report['session1d']['ipu_cost'][0]:.2f} -> {report['session1d']['ipu_cost'][1]:.2f}")
    for o in out:
        k = o["session"]
        print(f"   Session {k}: inventory {inv0.get(k)} -> {o['inv']:.2f}e18 ({o['n_ne']} shots), log C_tau "
              f"{conf0.get(k)} -> {o['z'] if o['z'] is None else round(o['z'], 3)} ({o['n_ipu']} shots)")


STAGES = {"tf": stage_tf, "circuit": stage_circuit, "aux": stage_aux, "density": stage_density, "plasma": stage_plasma, "runaway": stage_runaway, "position": stage_position, "camera": stage_camera,
          "scatter": stage_scatter, "termination": stage_termination, "breakdown": stage_breakdown, "wall": stage_wall,
          "joint": stage_joint, "joint3b": stage_joint3b, "plasma1d": stage_plasma1d, "wallgas": stage_wallgas, "session1d": stage_session1d}

if __name__ == "__main__":
    for name in sys.argv[1:] or [k for k in STAGES if k not in ("plasma1d", "wallgas", "session1d", "joint3b")]:
        t0 = time.time()
        STAGES[name]()
        print(f"[{name}] {time.time() - t0:.0f} s")
