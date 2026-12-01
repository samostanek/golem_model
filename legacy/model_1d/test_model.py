"""Quick checks of the parts that must match the hardware description.  python test_model.py"""
import math

import numpy as np

from gm.circuit import toroidal_field
from gm.commandline import parse
from gm.fpga import Fpga, PidConfig, wrap14
from gm.params import default_params
from gm.shots import load


def test_wrap14_is_the_K2_quirk():
    assert wrap14(8191) == 8191 and wrap14(8192) == -8192 and wrap14(-8193) == 8191


def test_output_integrator_rate_is_954_per_second_at_Kp_4096():
    f = Fpga(PidConfig(setpoint="0,1000", Kp=4096, sees_chamber=False, amps_per_count=1.0))
    h = 1e-5
    for i in range(100):                     # 1 ms with error = +1000 counts
        v = f.step(i * h, h, 0.0)
    assert abs(f.dac_code_value - 954) <= 2, f.dac_code_value


def test_K1_overflow_jumps_to_the_opposite_full_scale():
    f = Fpga(PidConfig(setpoint="0,0", feed_forward="0,8000", Kp=4096, sees_chamber=False, amps_per_count=1.0))
    h = 1e-5
    for i in range(300):                     # Ip = -2000 counts -> error +2000, control + 8000 FF leaves 14 bits
        f.step(i * h, h, -2000.0)
    assert f.overflowed and f.dac_code_value == -8192


def test_K19_window_end_drops_dac_to_zero():
    f = Fpga(PidConfig(setpoint="0,1000", Kp=4096, window_s=0.050, sees_chamber=False, amps_per_count=1.0))
    h = 1e-4
    v_in = [f.step(i * h, h, 0.0) for i in range(499)]
    assert abs(v_in[-1]) > 1.0
    assert f.step(0.050, h, 0.0) == 0.0


def test_commandline_and_window():
    line = ("./Dirigent.sh --discharge --infrastructure.bt_ecd \"U_Bt=850,t_Bt=1000,U_cd=310,t_cd=1200,O_Bt='CW',O_cd='CW'\" "
            "--infrastructure.workinggas \"S_mode='p_wg',S_gas='H',p_H=11,U_v=0\" "
            "--infrastructure.currentstabilization \"main_switch='off',FPGA_waveform='0,0;12,5000;67,5000',"
            "PID_Kp=-1024,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.2.0'\" --comment \"x\"")
    sc = parse(line)
    assert (sc.U_bt, sc.U_cd, sc.pressure_mpa) == (850.0, 310.0, 11.0)
    assert sc.pid.Kp == -1024 and math.isclose(sc.pid.window_s, 0.075) and sc.cs_waveform == ""



def test_version_1_3_0_sets_the_130_ms_window_and_the_K1_fix():
    line = ("./Dirigent.sh --discharge --infrastructure.currentstabilization \"main_switch='off',"
            "FPGA_waveform='0,0;130,0',waveform_FF='0,8000;120,8000;125,0',PID_Kp=0,FPGA_bitstream_version='1.3.0'\"")
    sc = parse(line)
    assert math.isclose(sc.pid.window_s, 0.130) and sc.pid.k1_fixed
    for version in ("1.2.0", "1.1.1", "latest"):
        old = parse(line.replace("'1.3.0'", f"'{version}'"))
        assert not old.pid.k1_fixed and old.pid.window_s <= 0.075


def test_K1_fixed_holds_at_the_end_reached():
    f = Fpga(PidConfig(setpoint="0,0", feed_forward="0,8000", Kp=4096, sees_chamber=False, amps_per_count=1.0,
                       window_s=0.130, k1_fixed=True))
    h = 1e-5
    for i in range(300):
        f.step(i * h, h, -2000.0)
    assert not f.overflowed and f.dac_code_value == 8191
    assert f.step(0.1299, h, -2000.0) > 0 and f.step(0.1300, h, -2000.0) == 0.0   # K19 step at 130 ms

def test_fpga_model_matches_the_1_3_0_rtl():
    """DAC A of gm/fpga against the 1.3.0 RTL under Verilator (tools/rtl_1.3.0, traces in data/rtl/): step, trapezoid
    ramp and #55094's recorded Ip; Kp -1024/-4096, Ki 0/-1/-2, with and without T2's feed-forward; through
    saturation and the 130 ms window end. Within 1 % of full scale at every 0.1 ms sample (the one that straddles
    the window end excluded)."""
    from pathlib import Path
    st = np.load(Path(__file__).with_name("data") / "rtl" / "rtl_traces_1.3.0.npz")
    sp, ff = str(st["SP"]), str(st["FF"])
    h, n, sps = 25e-6, 5400, 4
    t = np.arange(n) * h
    s = load(55094)
    tp, ip = s.signal("Ip")
    waves = {"step": np.floor(np.where((t >= 0.010) & (t < 0.060), 5000, 0)),
             "ramp": np.floor(np.interp(t * 1e3, [0, 4, 24, 46, 62, 135], [0, 0, 6500, 6500, 0, 0])),
             "rec55094": np.floor(np.interp(t, tp, ip, left=0, right=0) / 1.2)}
    tt = (np.arange(n // sps) + 1) * sps * h
    edge = np.abs(tt - 0.130) < 1.5 * sps * h
    for key in [k for k in st.files if "|" in k]:
        w, kp, ki, f = key.split("|")
        fp = Fpga(PidConfig(setpoint=sp, feed_forward=ff if f == "ff1" else "", Kp=int(kp[2:]), Ki=int(ki[2:]),
                            window_s=0.130, k1_fixed=True, amps_per_count=1.0))
        out = []
        for i in range(n):
            fp.step(i * h, h, float(waves[w][i]))
            out.append(fp.dac_code_value if i * h < 0.130 else 0)
        d = np.abs(np.array(out)[sps - 1::sps] - st[key].astype(int)) / 8192
        assert np.max(np.where(edge, 0, d)) < 0.01, (key, float(np.max(np.where(edge, 0, d))))


def test_bt_fit_reproduces_55094():
    s = load(55094)
    t, b = s.signal("Bt")
    model = toroidal_field(t, s.U_bt, s.t_bt, default_params().machine)
    assert np.sqrt(np.mean((model - b) ** 2)) < 0.006


def test_measured_amplifier_and_sign():
    m = default_params().machine
    assert 60 < m.amp_gain_A_per_V < 80                 # DAC A -> AE Techron, shots 54969-54984
    assert m.amp_gain_A_per_V * m.N_aux < 0              # positive DAC A lowers U_loop: Kp < 0 stabilizes
    assert PidConfig().sees_chamber is True and abs(PidConfig().amps_per_count - 1.34) < 0.01   # 54969-54983


def test_closed_form_circuit_step_equals_the_6x6_solve():
    """Transformer._solve (elimination in phi) against _solve_dense (numpy 6x6), every switch state."""
    import itertools
    from gm.circuit import Transformer
    m = default_params().machine
    rng = np.random.default_rng(1)
    for on, clamped, plasma, aux in itertools.product((False, True), (False, True), ("none", "circuit", "prescribed"),
                                                      ("current", "voltage")):
        tr = Transformer(m, 320.0)
        tr.primary_on, tr.clamped = on, clamped and on
        tr.Uc, tr.I1, tr.Ich, tr.Ip, tr.Ia = rng.normal(0, [200, 2000, 300, 4000, 50])
        tr.phi, tr.F = 0.05 + 0.1 * rng.random(), rng.normal(0, 100)
        tr.Lp_prev = 1.3e-6 if plasma == "circuit" else None
        a = tr._solve(2e-5, plasma, 2e-3, 1.2e-6, 3000.0, aux, 30.0)
        b = tr._solve_dense(2e-5, plasma, 2e-3, 1.2e-6, 3000.0, aux, 30.0)
        assert np.allclose(a, b, rtol=1e-9, atol=1e-9), (on, clamped, plasma, aux, a, b)


def _result(t_ms, ip, t_start_ms, t_end_ms):
    from gm.simulate import Result
    return Result(None, t_ms * 1e-3, {"Ip": ip}, t_start_ms * 1e-3, t_end_ms * 1e-3, "test", {})


def test_trapezoid_metrics_score_a_perfect_trapezoid_zero():
    from gm.trapezoid import metrics, target_at
    tgt = (7500, 3.6, 24, 46, 62)
    t = np.arange(0, 80, 0.025)
    m = metrics(_result(t, target_at(tgt, t), 3.6, 62.5), tgt)
    assert m["ok"]
    for k in ("rms_pct", "flat_rms_pct", "flat_pp_pct", "flat_offset_pct", "up_lin_rms_pct", "down_lin_rms_pct",
              "overrun_ms"):
        assert m[k] == 0, (k, m[k])
    assert abs(m["up_rate_kA_ms"] - 7.5 / 20.4) < 1e-3 and abs(m["down_rate_kA_ms"] + 7.5 / 16) < 1e-3
    assert m["flat_mean_kA"] == 7.5 and abs(m["t_below10_ms"] - (62 - 1.6)) < 0.05
    m = metrics(_result(t, 1.02 * target_at(tgt, t), 3.6, 62.5), tgt)    # 2 % high everywhere
    assert abs(m["flat_offset_pct"] - 2) < 0.01 and abs(m["flat_rms_pct"] - 2) < 0.01


def test_fit_trapezoid_recovers_a_known_trapezoid():
    from gm.trapezoid import fit_trapezoid, target_at
    tgt = (7000, 3.6, 22, 44, 60)
    t = np.arange(0, 80, 0.025)
    ip = target_at(tgt, t) + np.random.default_rng(2).normal(0, 50, t.size)
    f = fit_trapezoid(t, ip, 60.0)
    assert abs(f["I"] / 7000 - 1) < 0.01, f
    assert abs(f["tr"] - 22) < 0.5 and abs(f["tf"] - 44) < 0.5 and abs(f["te"] - 60) < 0.5, f
    assert f["rms_pct"] < 1.0, f


# T2 of build_flattop.py (report/flattop-data.json) as of the dated README entry that last changed it. When the model
# changes on purpose, rerun build_flattop.py --design and update these numbers together with that README entry.
T2_RAD = "1000,0;4000,0;9000,2;14000,4;19000,5;24000,6;29000,10;34000,15;39000,16;44000,16;49000,16;54000,15;59000,0;67325,0"
T2_VER = "1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,2;34000,4;39000,7;44000,8;49000,7;54000,5;59000,0;67325,0"
T2_SP = "0,0;3.6,0;24,5597;46,5597;62,0;64,0"
T2_FF = ("0,0;3.6,0;4.6,-3000;6,0;8,7200;11,3417;15,-5443;19,-7200;23,-7200;"
         "28,-3156;33,2378;38,5483;43,6859;48,7200;54,7200;64,0")
# 2026-12-02 (README "0D joint refit and the within-Session spread"): the round-3 T2 command (fixed here) on the new 0D
# constants (probe shots out of stages density/wall/camera, stage joint with the spread objective). It no longer is the
# current T2 design; the numbers moved from 9.6 / 6.7 / 7.945 / 56.5 (round 3, 2026-11-30) because the reference wall's
# plasma changed with the constants (not attributed constant by constant): the flat top runs 0.14 kA higher, the fixed
# feed-forward fits it worse (rms 12.4 %), and the flux quench comes ~1 ms earlier (phi_quench 0.181 -> 0.175).
T2_EXPECTED = {"rms_pct": 12.36, "flat_rms_pct": 8.87, "flat_mean_kA": 8.08, "t_below10_ms": 55.6}   # 2026-12-02
T2_TOL = {"rms_pct": 0.5, "flat_rms_pct": 0.5, "flat_mean_kA": 0.15, "t_below10_ms": 1.5}


def test_build_flattop_T2_numbers_hold():
    from gm.trapezoid import command, metrics, pid_group, pos_group, simulate
    cmd = command(parts=[pos_group(T2_RAD, T2_VER), pid_group(T2_SP, -4096, 0, ff=T2_FF, version="1.3.0")])
    _, r = simulate(cmd, record_ms=80.0, h=25e-6)
    m = metrics(r, (7500, 3.6, 24, 46, 62))
    for k, v in T2_EXPECTED.items():
        assert abs(m[k] - v) <= T2_TOL[k], (k, m[k], v)


def test_runaway_beam_carries_on_after_the_thermal_quench():
    """With runaways on, the thermal quench leaves a beam that the circuit keeps (the 1.4-1.6 kA tails of #55094,
    #55118); with re_factor 0 (the adopted value: runaways are not calibrated, README 2026-11-30) the current goes
    with the plasma."""
    from gm.trapezoid import command, pid_group, pos_group, simulate
    cmd = command(parts=[pos_group(T2_RAD, T2_VER), pid_group(T2_SP, -4096, 0, ff=T2_FF, version="1.3.0")])
    tails = []
    for f in (0.0, 1e-3):                             # quench on the flat top, where the beam is large
        _, r = simulate(cmd, record_ms=80.0, h=25e-6, overrides={"re_factor": f, "phi_quench": 0.15})
        assert r.t_end is not None
        k = (r.t > r.t_end + 1e-3) & (r.t < r.t_end + 3e-3)
        tails.append(float(np.mean(r.traces["Ip"][k])))
    assert abs(tails[0]) < 50 and tails[1] > 300, tails


def test_post_plasma_avalanche_margin():
    """Item 13: after the plasma the Townsend avalanche is integrated again from the seed; a strong loop voltage
    breaks the gas down again (margin >= 1), a weak one does not."""
    from gm.plasma import Plasma0D
    P = default_params()
    margins = []
    for U in (0.3, 30.0):
        pl = Plasma0D(P.plasma, P.machine, 12.0)
        pl.phase = "ended"
        for i in range(400):                          # 4 ms at 10 us
            pl.step(i * 1e-5, 1e-5, U, 0.0, 0.3, 1.0, 0.0, 0.0)
        margins.append(pl.rebreak_margin)
    assert margins[0] < 1 <= margins[1], margins


def test_particle_balance_conserves_and_releases():
    """dens_model 1: with recycling 1 and no wall release, n_e + n0 stays the ionizable fill; recycling < 1 loses
    particles to the wall; a wall inventory is released while ohmic power flows (round 3, 2026-11-30)."""
    from gm.plasma import Plasma0D
    P0 = default_params().updated(dens_model=1, fuel_fraction=0.25, tau_p=3e-3, k_wall=50.0, k_wall_exp=1.0)

    def total(**kw):
        P = P0.updated(**kw)
        pl = Plasma0D(P.plasma, P.machine, 12.0)
        pl.phase, pl.t_start = "plasma", 0.0
        pl.n_e, pl.n0, pl.Te = P.plasma.n_bd, P.plasma.fuel_fraction * pl.n_fill, 20.0
        pl.Q = P.plasma.wall_inventory * 1e18
        pl.W = pl._w_of(pl.Te)
        for i in range(400):                          # 20 ms at 50 us, 5 kA at 2 V
            pl.step(i * 5e-5, 5e-5, 2.0, 5000.0, 0.5, 1.0, 0.0, 0.0)
        return pl.n_e + pl.n0, P.plasma.fuel_fraction * pl.n_fill, pl.Q
    tot, fill, _ = total(recycling=1.0, wall_inventory=0.0)
    assert abs(tot / (fill + P0.plasma.n_bd) - 1) < 1e-6, (tot, fill)
    tot, fill, _ = total(recycling=0.8, wall_inventory=0.0)
    assert tot < 0.5 * fill, (tot, fill)
    tot, fill, Q = total(recycling=1.0, wall_inventory=2.0)
    assert Q < 2e18 and abs((tot + Q) / (fill + P0.plasma.n_bd + 2e18) - 1) < 1e-6, (tot, Q, fill)


# ---- 1D plasma (gm/plasma1d.py, round 4) ----------------------------------------------------------------------------

def _p1d(**kw):
    from gm.plasma1d import Plasma1D
    P = default_params().updated(plasma_model=1, **kw)
    return Plasma1D(P.plasma, P.machine, 12.0), P


def test_1d_current_mode_decays_at_the_resistive_rate():
    """B = J1(k r), B(a) = 0 (k a = 3.832) decays at eta k^2 / mu0 under uniform eta."""
    from scipy.special import j1
    pl, _ = _p1d(nr=60)
    a, eta0 = pl.m.a, 1e-4
    k = 3.8317 / a
    I = 2 * math.pi * pl.rf / 4e-7 / math.pi * j1(k * pl.rf)                      # I = 2 pi r B / mu0
    eta = np.full(pl.N, eta0)
    rate = eta0 * k**2 / (4e-7 * math.pi)
    dt = 0.01 / rate
    I1 = I.copy()
    for _ in range(100):                                                           # one e-fold
        I1 = pl._diffuse_current(I1, eta, 0.0, dt)
    got = -math.log(I1[pl.N // 2] / I[pl.N // 2])
    assert abs(got - 1.0) < 0.015, got


def test_1d_steady_current_follows_spitzer():
    """Held at fixed Ip with fixed eta(r), the current relaxes to a uniform E: j ~ 1/eta."""
    pl, _ = _p1d(nr=40)
    x = pl.rc / pl.m.a
    eta = 1e-4 / (1 - 0.9 * x**2) ** 1.5
    I = np.zeros(pl.N)
    for _ in range(400):
        I = pl._diffuse_current(I, eta, 5000.0, 1e-3)
    j = (I - np.concatenate(([0.0], I[:-1]))) / pl.A
    E = eta * j
    assert np.max(np.abs(E / E.mean() - 1)) < 1e-3, E


def test_1d_conduction_mode_decays_at_chi_j01_squared():
    """T = J0(2.405 r / a), T(a) = 0, no sources: decays at chi 2.405^2 / a^2 (sets chi0 = a^2 / (5.78 tau_E))."""
    from scipy.special import j0
    pl, _ = _p1d(nr=60)
    a, chi = pl.m.a, 10.0
    T = 1000 * j0(2.405 * pl.rc / a)
    c = np.full(pl.N, 1.0)
    chi_f = np.full(pl.N, chi)
    rate = chi * 2.405**2 / a**2
    dt = 0.01 / rate
    T1 = T.copy()
    for _ in range(100):
        T1 = pl._conduct(T1, c, c, chi_f, 0.0, np.zeros(pl.N), dt, 0.0)
    got = -math.log(T1[0] / T[0])
    assert abs(got - 1.0) < 0.015, got


def test_1d_relaxed_resistance_matches_the_profile_integral():
    """Prescribed T = Te0 (1 - x^2)^alpha_T: R_eff -> 2 pi R0 / (pi a^2 <sigma>), <sigma> = sigma0 / (1 + 1.5 alpha_T)."""
    pl, P = _p1d(nr=80, profile_1d=0)
    Te0 = 100.0
    pl.T = Te0 * (1 - (pl.rc / pl.m.a) ** 2) ** pl.alpha_T
    eta = pl._eta(pl.T)
    for _ in range(300):
        pl.I = pl._diffuse_current(pl.I, eta, 5000.0, 1e-3)
    pl.n_vol = 1e18
    pl._derived(5000.0)
    eta0 = P.plasma.eta_mult * pl.zeff / (1544.0 * Te0**1.5)
    R = 2 * math.pi * pl.m.R0 / (math.pi * pl.m.a**2) * eta0 * (1 + 1.5 * pl.alpha_T)
    assert abs(pl.R_eff / R - 1) < 0.005, (pl.R_eff, R)
    assert abs(pl.li - math.log(1.65 + 0.89 * 1.5 * pl.alpha_T)) < 0.05, pl.li    # IAEA-FP PDF 259, nu_j = 1.5 alpha_T


def test_1d_startup_handover_keeps_energy_and_current():
    """End of the 0D start-up: the profiles keep the 0D stored energy and Ip, with the current relaxed (uniform E)."""
    pl, P = _p1d(nr=40, Te_switch=30.0)
    pl.t_now = pl.t_start = 0.0
    pl.phase = "plasma"
    pl._start_plasma(500.0)
    assert pl.in_startup
    pl.n_e, pl.Te = 1e18, 35.0
    W0 = Plasma0D_w(pl)
    pl._handover(500.0)
    assert not pl.in_startup and pl.t_switch == 0.0
    assert abs(pl.W / W0 - 1) < 0.01, (pl.W, W0)
    assert abs(pl.I[-1] - 500.0) < 1e-9
    E = pl.eta * pl.j
    assert np.max(np.abs(E / E.mean() - 1)) < 1e-6


def Plasma0D_w(pl):
    from gm.plasma import Plasma0D
    return Plasma0D._w_of(pl, pl.Te)


def test_1d_poynting_balance_in_a_discharge():
    """U_a Ip = P_ohm + d(1/2 L_i Ip^2)/dt in the full 1D discharge (flat top, 15-25 ms), L_i = mu0 R0 l_i / 2."""
    from gm.simulate import Scenario, run
    P = default_params().updated(plasma_model=1)
    res = run(Scenario(), P)
    o, t = res.traces, res.t
    Li = 4e-7 * math.pi * P.machine.R0 * o["li"] / 2
    Wm = 0.5 * Li * o["Ip"] ** 2
    k = (t > 0.015) & (t < 0.025)
    lhs = np.mean((o["U_a"] * o["Ip"])[k])
    rhs = np.mean((o["Pohm"] + np.gradient(Wm, t))[k])
    assert abs(lhs / rhs - 1) < 0.03, (lhs, rhs)


# ---- round 5: radiation table and wall gas impurities -------------------------------------------------------------

def test_lz_table_reproduces_the_adas_rows():
    """gm/radiation.py returns Table 2 of docs/research/atomic-radiation-data.md at its nodes and interpolates between."""
    from gm.radiation import lz_mix
    assert abs(float(lz_mix(20.0, 1e15, 0.0)[0]) / 1.1e-31 - 1) < 1e-6
    assert abs(float(lz_mix(50.0, 1e16, 1.0)[0]) / 6.6e-32 - 1) < 1e-6
    assert abs(float(lz_mix(100.0, 1e15, 0.0)[1]) - 3.3) < 1e-9
    mid = float(lz_mix(20.0, 10 ** 15.5, 0.0)[0])                 # log-linear between 1.1e-31 and 5.8e-32
    assert abs(mid / math.sqrt(1.1e-31 * 5.8e-32) - 1) < 1e-6, mid
    assert float(lz_mix(1e3, 1e20, 0.5)[0]) == float(lz_mix(200.0, 1e16, 0.5)[0])   # clipped to the table


def test_wall_gas_brings_its_impurities():
    """imp_model 1: the impurity atoms the wall gas releases are wall_O_ratio x the hydrogen atoms released (no outflux
    yield, no loss: tau_Z long), so n_Zw = wall_O_ratio x (Q0 - Q)."""
    from gm.plasma import Plasma0D
    P = default_params().updated(dens_model=1, imp_model=1, lz_model=1, wall_yield=0.0, wall_O_ratio=0.3, tau_Z=1e3,
                                 wall_inventory=2.0, k_wall=50.0, k_wall_exp=1.0, recycling=1.0)
    pl = Plasma0D(P.plasma, P.machine, 12.0)
    pl.phase, pl.t_start = "plasma", 0.0
    pl.n_e, pl.n0, pl.Te = 1e18, P.plasma.fuel_fraction * pl.n_fill, 20.0
    pl.Q = 2e18
    pl.W = pl._w_of(pl.Te)
    for i in range(200):
        pl.step(i * 5e-5, 5e-5, 2.0, 5000.0, 0.5, 1.0, 0.0, 0.0)
    released = 2e18 - pl.Q
    assert released > 1e17 and abs(pl.nZw / (0.3 * released) - 1) < 1e-3, (pl.nZw, released)
    assert abs(pl.f_Z - (P.plasma.f_imp + pl.nZw / pl.n_e)) < 1e-12 and pl.zeff > 1.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
