"""Run one GOLEM discharge: banks, transformer, plasma, stabilizations, FPGA PID."""
from dataclasses import dataclass, field
import math

import numpy as np

from .circuit import Transformer, toroidal_field
from .fpga import Fpga, PidConfig, pwl_value
from .params import MU0, default_params
from .plasma import Plasma0D
from .plasma1d import Plasma1D


def parse_awg(text):
    """Rigol waveform 't_us,value;...' -> [(t [s], value)], or None."""
    if not text:
        return None
    pts = []
    for part in text.replace(" ", "").split(";"):
        if part:
            t, v = part.split(",")
            pts.append((float(t) * 1e-6, float(v)))
    return pts


def awg_value(pts, t):
    """Value of a burst waveform; 0 before its first point, idle (0) after its last one."""
    if not pts or t < pts[0][0] or t > pts[-1][0]:
        return 0.0
    return pwl_value(pts, t)


@dataclass
class Scenario:
    """What a Dirigent-style command line sets. Voltages are what the banks REACH
    (the 2026 shots reach ~0.96 x the request: use bank_reach to convert)."""
    U_bt: float = 775.0
    U_cd: float = 320.0
    t_bt_us: float = 1000.0
    t_cd_us: float = 1200.0
    pressure_mpa: float = 12.0
    radial_waveform: str = ""         # position stabilization, 't_us,V;...'
    vertical_waveform: str = ""
    cs_waveform: str = ""             # legacy open-loop current stabilization
    pid: PidConfig = None             # real_time_pid
    record_ms: float = 100.0
    bank_reach: float = 0.96          # reached / requested (U_CD_final / request on 2026 shots)
    name: str = ""


@dataclass
class Result:
    scenario: Scenario
    t: np.ndarray
    traces: dict
    t_start: float
    t_end: float
    end_reason: str
    summary: dict = field(default_factory=dict)
    profiles: dict = None             # 1D only: snapshots every 1 ms, {"t", "r", "T", "j", "q", "ne"}

    @property
    def duration_ms(self):
        if self.t_start is None:
            return 0.0
        return ((self.t_end if self.t_end is not None else self.t[-1]) - self.t_start) * 1e3


def run(sc, params=None, h=20e-6, rng=None, overrides=None):
    P = params or default_params()
    if overrides:
        P = P.updated(**overrides)
    m, pl = P.machine, P.plasma
    U_bt = sc.U_bt * sc.bank_reach
    U_cd = sc.U_cd * sc.bank_reach
    t_bt, t_cd = sc.t_bt_us * 1e-6, sc.t_cd_us * 1e-6
    n = int(round(sc.record_ms * 1e-3 / h))
    t = np.arange(n) * h
    Bt = toroidal_field(t, U_bt, t_bt, m)
    Bt_l = Bt.tolist()
    tr = Transformer(m, U_cd)
    plasma = (Plasma1D if pl.plasma_model == 1 else Plasma0D)(pl, m, sc.pressure_mpa, rng)
    one_d = pl.plasma_model == 1
    snaps = {"t": [], "r": None, "T": [], "j": [], "q": [], "ne": []}
    snap_every = max(int(round(1e-3 / h)), 1)
    fpga = Fpga(sc.pid) if sc.pid else None
    rad, ver, cs = parse_awg(sc.radial_waveform), parse_awg(sc.vertical_waveform), parse_awg(sc.cs_waveform)
    names = ["U_loop", "Ip", "Ich", "I1", "Uc", "phi", "Ia", "Vaux", "dac", "Te", "ne", "q", "shift", "r_mm", "z_mm",
             "Prad", "Pohm", "I_re", "li", "Te_avg", "q0", "U_a", "f_Z"]
    tr_out = {k: [0.0] * n for k in names}              # Python lists: per-element writes are cheaper than numpy's
    wave = {}
    for key, pts in (("rad", rad), ("ver", ver), ("cs", cs)):
        if pts:                                         # awg_value on the whole time base (0 outside the burst)
            pt, pv = np.array([q[0] for q in pts]), np.array([q[1] for q in pts])
            wave[key] = np.where((t < pt[0]) | (t > pt[-1]), 0.0, np.interp(t, pt, pv)).tolist()
    cs_I = 0.0                       # open-loop (Rigol) current command after its lag
    Lp_last = None                   # plasma inductance of the previous circuit step (coupling_consistent)
    t_l = t.tolist()
    for i in range(n):
        ti = t_l[i]
        if ti >= t_cd:
            tr.fire()
        # actuators
        I_cmd = 0.0
        dac = 0.0
        aux_on = fpga is not None or (cs is not None and m.awg_amp_powered)
        if fpga is not None:
            measured = tr.Ip + (tr.Ich if sc.pid.sees_chamber else 0.0)
            dac = fpga.step(ti, h, measured)
            I_cmd += m.amp_gain_A_per_V * dac
        if cs is not None and m.awg_amp_powered:
            target = m.amp_gain_A_per_V * m.awg_volts_per_unit * wave["cs"][i]
            cs_I = cs_I + (target - cs_I) * min(1.0, h / m.awg_tau) if m.awg_tau > 0 else target
            I_cmd += cs_I
        Bc_r = pl.g_radial_mT * 1e-3 * wave["rad"][i] if rad else 0.0
        Bc_z = pl.g_vertical_mT * 1e-3 * wave["ver"][i] if ver else 0.0
        # plasma acts on the loop voltage of the previous step
        lam = tr.lam(tr.phi)
        core_ratio = max(0.0, (lam - m.Lam_air) / m.Lam0)
        plasma.step(ti, h, tr.U_loop, tr.Ip, Bt_l[i], core_ratio, Bc_r, Bc_z, phi=tr.phi)
        if plasma.phase == "plasma":
            Rp, Lp = plasma.loop_resistance(tr.Ip), plasma.inductance()
            if pl.coupling_consistent and Lp_last is not None:       # circuit's d(L I)/dt -> L dI/dt + 1/2 I dL/dt
                Rp = max(Rp - 0.5 * (Lp - Lp_last) / h, 0.2 * Rp)
            Lp_last = Lp
            tr.step(h, "circuit", Rp=Rp, Lp=Lp, I_aux_cmd=I_cmd, aux_active=aux_on)
        elif plasma.phase == "runaway":              # the beam: an inductive loop that loses its current in tau_re_post
            if plasma.re_jump:                       # thermal quench: Ip drops to the beam current in one step
                plasma.re_jump = False
                tr.step(h, "prescribed", Ip_set=plasma.I_re, I_aux_cmd=I_cmd, aux_active=aux_on)
            else:
                Lp = plasma.inductance()
                tr.step(h, "circuit", Rp=Lp / pl.tau_re_post, Lp=Lp, I_aux_cmd=I_cmd, aux_active=aux_on)
        else:
            tr.step(h, "none", I_aux_cmd=I_cmd, aux_active=aux_on)
        o = tr_out
        o["U_loop"][i] = tr.U_loop; o["Ip"][i] = tr.Ip; o["Ich"][i] = tr.Ich; o["I1"][i] = tr.I1
        o["Uc"][i] = tr.Uc; o["phi"][i] = tr.phi; o["Ia"][i] = tr.Ia; o["Vaux"][i] = tr.V_aux
        o["dac"][i] = dac; o["Te"][i] = plasma.Te; o["ne"][i] = plasma.n_e
        o["q"][i] = plasma.q if plasma.phase == "plasma" else np.nan
        o["shift"][i] = math.hypot(plasma.shift_r, plasma.shift_z)
        o["r_mm"][i] = plasma.shift_r * m.a * 1e3; o["z_mm"][i] = plasma.shift_z * m.a * 1e3   # column centre, signed
        o["Prad"][i] = plasma.Prad; o["Pohm"][i] = plasma.Pohm; o["I_re"][i] = plasma.I_re; o["f_Z"][i] = plasma.f_Z
        live = plasma.phase == "plasma"
        o["li"][i] = plasma.li_now() if live else np.nan
        if one_d:
            o["Te_avg"][i] = plasma.Te_avg if live else np.nan
            o["q0"][i] = plasma.q0 if live else np.nan
            o["U_a"][i] = plasma.U_a if live else np.nan
            if live and i % snap_every == 0:
                pr = plasma.profiles()
                snaps["t"].append(ti); snaps["r"] = pr["r"]
                for key in ("T", "j", "q", "ne"):
                    snaps[key].append(pr[key])
        else:
            o["Te_avg"][i] = plasma.Te * pl.profile if live else np.nan
            o["q0"][i] = np.nan; o["U_a"][i] = np.nan
    tr_out = {k: np.array(v) for k, v in tr_out.items()}
    tr_out["U_drive"] = tr_out["U_loop"].copy()                      # d(phi)/dt of the core: the plasma loop's drive
    if pl.loop_pickup:                                                # what the U_loop pickup at b_loop measures
        L_out = MU0 * m.R0 * (math.log(8 * m.R0 / pl.b_loop) - 2)     # external flux the pickup does not link
        tr_out["U_loop"] = tr_out["U_loop"] - L_out * np.gradient(tr_out["Ip"], t)
    res = Result(sc, t, tr_out, plasma.t_start, plasma.t_end,
                 plasma.end_reason or ("plasma outlasted the record" if plasma.t_start else "no breakdown"))
    if one_d and snaps["t"]:
        res.profiles = {k: (np.array(v) if v is not None else None) for k, v in snaps.items()}
    res.summary = summarize(res, Bt)
    res.summary["rebreakdown_margin"] = round(plasma.rebreak_margin, 3)     # >= 1: the gas breaks down again (item 13)
    res.summary["t_rebreakdown_ms"] = None if plasma.t_rebreak is None else round(plasma.t_rebreak * 1e3, 2)
    if plasma.t_end is not None:
        k = (t > plasma.t_end + 1e-3) & (t < plasma.t_end + 3e-3)
        res.summary["re_tail_kA"] = round(float(np.mean(tr_out["Ip"][k])) / 1e3, 3) if k.any() else None
        res.summary["t_re_end_ms"] = None if plasma.t_re_end is None else round(plasma.t_re_end * 1e3, 2)
    res.summary["k1_overflow"] = bool(fpga.overflowed) if fpga else False
    return res


def summarize(res, Bt):
    o, t = res.traces, res.t
    s = {"duration_ms": round(res.duration_ms, 2), "end_reason": res.end_reason,
         "t_start_ms": None if res.t_start is None else round(res.t_start * 1e3, 2),
         "t_end_ms": None if res.t_end is None else round(res.t_end * 1e3, 2)}
    if res.t_start is not None:
        te = res.t_end if res.t_end is not None else t[-1]
        k = (t >= res.t_start) & (t <= te)
        s["Ip_max_kA"] = round(o["Ip"][k].max() / 1e3, 2)
        s["Bt_max_T"] = round(Bt.max(), 3)
        s["phi_end_Vs"] = round(o["phi"][k][-1], 4)
        s["U_loop_mean_V"] = round(o["U_loop"][k].mean(), 2)
        q = o["q"][k]
        s["q_min"] = round(np.nanmin(q[o["Ip"][k] > 1000]), 2) if np.any(o["Ip"][k] > 1000) else None
        s["Te0_max_eV"] = round(o["Te"][k].max(), 1)
        s["ne_mean"] = float(f"{o['ne'][k].mean():.3g}")
        dmax = res.scenario.pid.dac_volts_full_scale if res.scenario.pid else 1.0
        s["dac_saturated_ms"] = round(float(np.sum(np.abs(o["dac"][k]) > 0.99 * dmax) * (t[1] - t[0]) * 1e3), 1)
        s["Ia_max_A"] = round(float(np.abs(o["Ia"]).max()), 1)
        s["phi_start_Vs"] = round(float(o["phi"][np.searchsorted(t, res.t_start)]), 4)
        s["flux_used_Vs"] = round(s["phi_end_Vs"] - s["phi_start_Vs"], 4)
        s["Uc_end_V"] = round(float(o["Uc"][k][-1]), 1)
        s["Vaux_max_V"] = round(float(np.abs(o["Vaux"]).max()), 0)
    return s
