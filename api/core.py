"""Everything the web API needs from the model: session parameters, nominal runs, Monte Carlo, measured shots.

A *session* here is what the console runs in:
  - a fitted Session (kind "fitted", e.g. 4812): the wall inventory, confinement, impurity and start-up hazard factors
    calibrate.py fitted to that Session's shots, applied exactly as calibrate.shot_params does; Monte Carlo draws the
    within-Session spread only (session_known=True); its measured shots can be overlaid;
  - a new session (kind "new"): the median wall (default_params(wall="median")), Monte Carlo adds the spread between
    Sessions (session_known=False); nothing measured to compare with.
Every function is pure (no server-side state): the console sends its session config with each request.
"""
from dataclasses import asdict, dataclass, field, fields, replace
from functools import lru_cache
import json
import math
import os

import numpy as np

import calibrate
from gm.commandline import parse_verbose, to_line
from gm.montecarlo import run_many, stats
from gm.params import FITTED, Machine, Plasma, default_params
from gm.shots import DATA, load
from gm.simulate import run

TRACE_STEP_S = 50e-6          # traces sent to the browser are decimated to about this step
MC_MAX = int(os.environ.get("GM_MC_MAX", "200"))   # Monte Carlo copies per request (the public demo sets 100)
# traces of the 0D model worth plotting (q0 and U_a are NaN columns of the legacy 1D plasma)
TRACES = ["Ip", "U_loop", "Bt", "phi", "q", "Te", "Te_avg", "ne", "Ich", "I1", "Uc", "Ia", "Vaux", "dac", "Prad",
          "Pohm", "r_mm", "z_mm", "shift", "li", "I_re", "f_Z"]
MEASURED = ["Ip", "U_loop", "Bt", "Ich"]
PLASMA_ONLY = {"Te", "Te_avg", "ne", "li", "f_Z"}   # blanked after the plasma ends (no plasma left to describe)


class BadRequest(ValueError):
    """A request the model cannot run (bad line, unknown Session or parameter): the API answers 422."""


@dataclass
class SessionConfig:
    kind: str = "fitted"                  # "fitted" or "new"
    session: int | None = None            # Session number when kind == "fitted" (None: the reference Session)
    overrides: dict = field(default_factory=dict)
    record_ms: float = 100.0
    bank_reach: float | None = None       # None: the Scenario default (0.96)


# ---------------------------------------------------------------- JSON
def clean(x):
    """numpy scalars/arrays -> Python, NaN/inf -> None, recursively."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return clean(x.tolist())
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return v if math.isfinite(v) else None
    return x


def _series(a, digits=6):
    """Array -> list of floats rounded to `digits` significant digits (NaN -> None), to keep responses small."""
    out = []
    for v in np.asarray(a, dtype=float).tolist():
        out.append(float(f"{v:.{digits}g}") if math.isfinite(v) else None)
    return out


def _stride(t):
    h = float(t[1] - t[0]) if len(t) > 1 else TRACE_STEP_S
    return max(1, int(round(TRACE_STEP_S / h)))


# ---------------------------------------------------------------- Sessions
def _fitted_mtime():
    return FITTED.stat().st_mtime if FITTED.exists() else None


@lru_cache(maxsize=4)
def _base_params(mtime):
    return default_params(wall="median")


def base_params():
    """The fitted constants without any Session's wall (calibrate.params())."""
    return _base_params(_fitted_mtime())


def fitted_report():
    return json.loads(FITTED.read_text()) if FITTED.exists() else {"values": {}, "report": {}}


def reference_session():
    ref = (fitted_report().get("report") or {}).get("reference_session")
    return int(ref) if ref is not None else None


def known_sessions():
    return sorted(set(calibrate.session_inventory()) | set(calibrate.session_confinement()))


def session_params(k):
    """Params of Session k: the median constants with what stages density / plasma / joint fitted for k,
    as calibrate.shot_params applies them to a shot of k."""
    P = base_params()
    if P.plasma.dens_model != 1:
        return P
    kw = {}
    q = calibrate.session_inventory().get(k)
    if q is not None:
        kw["wall_inventory"] = q
    z = calibrate.session_confinement().get(k)
    if z is not None:
        kw["C_tau"] = P.plasma.C_tau * float(np.exp(z))
    w = calibrate.session_impurity().get(k)
    if w is not None:
        kw["f_imp"] = P.plasma.f_imp * float(np.exp(w))
    wh = calibrate.session_hazard().get(k)
    if wh is not None:
        kw["hazard_startup"] = P.plasma.hazard_startup * float(np.exp(wh))
    return P.updated(**kw) if kw else P


def _cached_shots():
    return sorted(int(p.stem) for p in DATA.glob("*.json") if p.stem.isdigit())


@lru_cache(maxsize=1)
def _index():
    path = DATA / "conductor_index.json"
    return {e["shot"]: e for e in json.loads(path.read_text())} if path.exists() else {}


def shots_by_session():
    smap = calibrate.session_map()
    out = {}
    for n in _cached_shots():
        out.setdefault(smap.get(n), []).append(n)
    return out


def list_sessions():
    inv, conf = calibrate.session_inventory(), calibrate.session_confinement()
    imp, haz = calibrate.session_impurity(), calibrate.session_hazard()
    ref = reference_session()
    by = shots_by_session()
    base = base_params().plasma
    rows = []
    for k in known_sessions():
        idx = [_index().get(n) or {} for n in by.get(k, [])]
        started = sorted(e.get("started_at") for e in idx if e.get("started_at"))
        rows.append({
            "session": k, "reference": k == ref,
            "wall_inventory_1e18": inv.get(k, base.wall_inventory),
            "C_tau_factor": round(math.exp(conf.get(k, 0.0)), 3),
            "f_imp_factor": round(math.exp(imp.get(k, 0.0)), 3),
            "hazard_factor": round(math.exp(haz.get(k, 0.0)), 3),
            "cached_shots": len(by.get(k, [])),
            "first_shot": min(by[k]) if by.get(k) else None,
            "last_shot": max(by[k]) if by.get(k) else None,
            "started_at": started[0] if started else None,
        })
    return {"reference": ref, "median_wall_inventory_1e18": base.wall_inventory, "sessions": rows}


def session_shots(k):
    if k not in known_sessions() and k not in shots_by_session():
        raise BadRequest(f"Session {k} is not in the shot index")
    rows = []
    for n in shots_by_session().get(k, []):
        e = _index().get(n) or {}
        p = e.get("parameters") or {}
        rows.append({"shot": n, "outcome": e.get("outcome"), "comment": e.get("comment"),
                     "U_Bt": e.get("U_Bt_final"), "U_cd": e.get("U_CD_final"),
                     "pressure_mpa": (p.get("infrastructure.working_gas") or {}).get("pressure_mpa"),
                     "duration_ms": e.get("t_plasma_duration") if (e.get("t_plasma_duration") or 0) > 0 else 0.0,
                     "stabilized": bool(e.get("current_stab") or e.get("position_stab") or e.get("real_time_pid"))})
    return {"session": k, "shots": clean(rows)}


# ---------------------------------------------------------------- parameters
def _coerce(name, value, current):
    if isinstance(current, bool):
        if isinstance(value, str):
            v = value.strip().lower()
            if v in ("1", "true", "on", "yes"):
                return True
            if v in ("0", "false", "off", "no"):
                return False
            raise BadRequest(f"{name} takes true/false, not {value!r}")
        return bool(value)
    try:
        if isinstance(current, int):
            f = float(value)
            if f != int(f):
                raise BadRequest(f"{name} is an integer, not {value!r}")
            return int(f)
        return float(value)
    except (TypeError, ValueError):
        raise BadRequest(f"{name} takes a number, not {value!r}") from None


def apply_overrides(P, overrides):
    if not overrides:
        return P
    current = {**asdict(P.machine), **asdict(P.plasma)}
    unknown = sorted(set(overrides) - set(current))
    if unknown:
        raise BadRequest(f"unknown parameter(s): {', '.join(unknown)} (see `params`)")
    return P.updated(**{k: _coerce(k, v, current[k]) for k, v in overrides.items()})


def list_params():
    P = base_params()
    fitted = set((fitted_report().get("values") or {}))
    rows = []
    for group, obj, cls in (("machine", P.machine, Machine), ("plasma", P.plasma, Plasma)):
        for f in fields(cls):
            v = getattr(obj, f.name)
            if isinstance(v, (bool, int, float)):
                rows.append({"name": f.name, "group": group, "value": clean(v),
                             "type": "bool" if isinstance(v, bool) else "int" if isinstance(v, int) else "float",
                             "fitted": f.name in fitted})
    return {"params": rows}


def params_for(cfg):
    """(Params, session_known, label) of a session config."""
    if cfg.kind == "new":
        P, known, label = base_params(), False, "new session (median wall)"
    elif cfg.kind == "fitted":
        k = cfg.session if cfg.session is not None else reference_session()
        if k not in known_sessions():
            raise BadRequest(f"Session {k} has no fitted wall state; `session list` shows the fitted ones")
        P, known, label = session_params(k), True, f"Session {k}"
    else:
        raise BadRequest(f"session kind must be 'fitted' or 'new', not {cfg.kind!r}")
    return apply_overrides(P, cfg.overrides), known, label


# ---------------------------------------------------------------- runs
def scenario_dict(sc):
    d = asdict(sc)
    return clean(d)


def scenario_for(command, cfg):
    try:
        sc, notes = parse_verbose(command)
    except ValueError as e:
        raise BadRequest(str(e)) from None
    if not (1.0 <= cfg.record_ms <= 500.0):
        raise BadRequest("record_ms must be within 1-500 ms")
    sc.record_ms = float(cfg.record_ms)
    if cfg.bank_reach is not None:
        if not (0.5 <= cfg.bank_reach <= 1.2):
            raise BadRequest("bank_reach must be within 0.5-1.2")
        sc.bank_reach = float(cfg.bank_reach)
    return sc, notes


def parse_command(command, cfg=None):
    sc, notes = scenario_for(command, cfg or SessionConfig())
    return {"scenario": scenario_dict(sc), "notes": notes, "line": to_line(sc)}


def _result_payload(res):
    k = _stride(res.t)
    traces = {}
    for name in TRACES:
        if name not in res.traces:
            continue
        y = res.traces[name]
        if name in PLASMA_ONLY and res.t_end is not None:     # the 0D plasma keeps its last state after the end
            y = np.where(res.t > res.t_end, np.nan, y)
        traces[name] = _series(y[::k])
    return {"summary": clean(res.summary), "duration_ms": round(res.duration_ms, 2), "end_reason": res.end_reason,
            "t_ms": _series(res.t[::k] * 1e3), "traces": traces}


def simulate(command, cfg):
    sc, notes = scenario_for(command, cfg)
    P, _, label = params_for(cfg)
    res = run(sc, P)
    return {"scenario": scenario_dict(sc), "notes": notes, "session_label": label, **_result_payload(res)}


def montecarlo(command, cfg, n=60, seed=0):
    if not (1 <= n <= MC_MAX):
        raise BadRequest(f"n must be within 1-{MC_MAX}")
    sc, notes = scenario_for(command, cfg)
    P, known, label = params_for(cfg)
    results = run_many(sc, n, P, seed=seed, session_known=known)
    t = results[0].t
    k = _stride(t)
    band = {}
    for name in ("Ip", "U_loop", "phi"):
        A = np.array([r.traces[name][::k] for r in results])
        p10, p50, p90 = np.percentile(A, [10, 50, 90], axis=0)
        band[name] = {"p10": _series(p10), "p50": _series(p50), "p90": _series(p90)}
    copies = [{"duration_ms": round(r.duration_ms, 2), "Ip_max_kA": clean(r.summary.get("Ip_max_kA") or 0.0),
               "end_reason": r.end_reason, "t_start_ms": clean(r.summary.get("t_start_ms"))} for r in results]
    return {"scenario": scenario_dict(sc), "notes": notes, "session_label": label, "session_known": known,
            "n": n, "seed": seed, "stats": clean(stats(results)), "copies": copies,
            "t_ms": _series(t[::k] * 1e3), "band": band}


# ---------------------------------------------------------------- measured shots
def _load(n):
    if not (DATA / f"{n}.json").exists():
        raise BadRequest(f"shot {n} is not cached in data/ (fetch_shots.py caches it)")
    return load(n)


def measured(n):
    s = _load(n)
    out = {}
    for name in MEASURED:
        sig = s.signal(name)
        if sig is None:
            continue
        t, v = sig
        k = _stride(t)
        out[name] = {"t_ms": _series(t[::k] * 1e3), "v": _series(v[::k])}
    ne = DATA / "ne" / f"{n}.csv"
    if ne.exists():
        a = np.loadtxt(ne, delimiter=",", ndmin=2)
        out["ne"] = {"t_ms": _series(a[:, 0]), "v": _series(a[:, 1])}
    m = s.meta
    return {"shot": n, "session": calibrate.session_map().get(n), "signals": out,
            "meta": clean({"comment": m.get("comment"), "outcome": m.get("outcome"),
                           "duration_ms": s.duration_ms, "t_start_ms": m.get("t_plasma_start"),
                           "t_end_ms": m.get("t_plasma_end"), "U_Bt": m.get("U_Bt_final"),
                           "U_cd": m.get("U_CD_final"), "pressure_mpa": s.pressure_mpa})}


def replay(n, cfg):
    """Shot n's own request, run in its Session (the median wall when that Session has no fitted state), with the
    measured signals and the request as a command line."""
    s = _load(n)
    sc, note = calibrate.as_run(s, calibrate.scenario_of(s))
    sc = replace(sc, record_ms=max(float(cfg.record_ms), sc.record_ms))
    k = calibrate.session_map().get(n)
    fitted = k in known_sessions()
    P = apply_overrides(session_params(k) if fitted else base_params(), cfg.overrides)
    res = run(sc, P)
    m = s.meta
    req = replace(sc, U_bt=m.get("U_bt_discharge_request") or s.params.get(
                      "infrastructure.toroidal_magnetic_field", {}).get("voltage_v") or sc.U_bt,
                  U_cd=m.get("U_cd_discharge_request") or s.params.get(
                      "infrastructure.toroidal_electric_field", {}).get("voltage_v") or sc.U_cd,
                  bank_reach=0.96, name=f"#{n}: {m.get('comment') or 'replay'}")
    notes = [f"run with the bank voltages reached on #{n}: U_Bt {sc.U_bt:g} V, U_cd {sc.U_cd:g} V"]
    if note:
        notes.append(note)
    if not fitted:
        notes.append(f"Session {k} has no fitted wall state: median wall")
    return {"shot": n, "session": k, "session_fitted": fitted, "line": to_line(req), "notes": notes,
            "scenario": scenario_dict(sc), "measured": measured(n), **_result_payload(res)}


def health():
    rep = fitted_report()
    return {"ok": True, "fitted_updated": rep.get("updated"), "reference_session": reference_session(),
            "cached_shots": len(_cached_shots()), "mc_max": MC_MAX}
