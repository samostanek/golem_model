"""Every constant of the GOLEM discharge model, with where it comes from.

Kinds (as in the KB): nominal (design value), measured, derived, fitted (by
calibrate.py against the shots in data/), assumed (a guess the shots do not pin
down; vary it before you trust a conclusion that depends on it).
KB = /Users/samuelstanek/Downloads/temp_golem_KB/claude_knowledge.
"""
from dataclasses import dataclass, field, replace
import json
import math
import os
from pathlib import Path

MU0 = 4e-7 * 3.141592653589793
E_CHARGE = 1.602176634e-19
K_BOLTZMANN = 1.380649e-23
M_E = 9.1093837e-31


@dataclass
class Machine:
    # geometry (KB golem/device-parameters.md, nominal)
    R0: float = 0.40                 # m, major radius
    a: float = 0.085                 # m, limiter radius
    # toroidal field: series RLC fired at t_Bt, crowbar diode at U_C = 0, then L/R decay
    C_bt: float = 0.194              # F, measured 2026-10-24
    L_bt: float = 2.49e-3            # H, fitted to Bt of 8 shots (rms 2.5 mT)
    R_bt: float = 57.1e-3            # ohm, fitted (L/R = 43.6 ms; KB: decay tau ~44 ms)
    k_bt: float = 0.0970             # T per kA of bank current, fitted (lumps the coil constant)
    # current-drive bank and primary
    C_cd: float = 0.155              # F, measured 2026-10-24
    N1: float = 33.35                # effective primary turns, fitted (KB: 12/20/24/48 UNRESOLVED)
    R1: float = 0.362                # ohm, whole primary circuit, fitted (KB 2010: ~0.95 ohm total)
    L_sigma: float = 11.2e-3         # H, primary leakage inductance, fitted
    thyristor: bool = True           # primary current cannot reverse
    crowbar: bool = True             # bank voltage clamped at >= 0
    # iron core: d(phi)/dF = Lam0 / (1 + (|phi|/phi_s)^phi_k) + Lam_air   [Wb per ampere-turn]
    Lam0: float = 7.23e-5            # Wb/At, unsaturated, fitted (2018 fit: M0/N1 = 0.6885 mH / 20 = 3.4e-5)
    phi_s: float = 0.125             # V s, saturation midpoint, fitted (2018 fit: 0.126)
    phi_k: float = 7.34              # steepness of the saturation, fitted
    Lam_air: float = 0.0             # Wb/At, saturated slope, fitted (went to 0)
    phi0: float = 0.0                # V s, remanent core flux at the shot start, assumed
    # chamber (liner) as a one-turn secondary (KB pipeline values)
    R_ch: float = 9.7e-3             # ohm
    L_ch: float = 1.0e-6             # H
    # AE Techron + auxiliary winding. The 2024 design has 50 turns (KB transformer §10); what matters
    # here is the EFFECTIVE coupling to the lumped core, fitted (stage aux) from shots 54969-54984,
    # whose real_time_pid record holds the AE Techron current. Negative: a positive current lowers U_loop.
    N_aux: float = -10.6             # effective turns, fitted (signed)
    R_aux: float = 0.3               # ohm (2024 design)
    L_aux_sigma: float = 1.0e-3      # H, leakage part only, assumed
    amp_gain_A_per_V: float = 70.0   # A per volt of DAC A, measured: 68-71 A/V on 14 shots 54969-54984
    amp_v_max: float = 300.0         # V, compliance, assumed (no limit seen in the data)
    amp_i_max: float = 400.0         # A, assumed. DAC A full scale (2.2 V) commands only +-150 A, which the scope record
                                     # of 54969-54984 follows; the open-loop shots imply about 325 A (stage circuit, 2026-11-30),
                                     # so 160 A (the earlier assumption) would clip them. No limit was seen in any record.
    amp_tau: float = 50e-6           # s, current-loop response of the amplifier, assumed
    awg_volts_per_unit: float = 2.15 / 14   # legacy waveform 14 -> 8000 counts = 2.15 V (#54984 comment);
                                            # the U_loop of the Nov-25 shots gives a consistent value (stage aux)
    awg_tau: float = 0.0             # s, first-order lag of the open-loop (Rigol) current, fitted with
                                     # awg_volts_per_unit in stage circuit (the current itself was never recorded)
    awg_amp_powered: bool = True     # HANDOFF 2026-11-21 says Conductor does not power the AE Techron, but the
                                     # U_loop of #55094/#55118/#54785/#55075 follows the waveform (stage aux):
                                     # about 150 A at the waveform's 14


@dataclass
class Plasma:
    # avalanche (Townsend, H2): alpha = A p exp(-B p / E), growth = v_d (alpha - 1/L_c)
    townsend_A: float = 500.0        # 1/(m Torr)
    townsend_B: float = 1.3e4        # V/(m Torr)
    L_c: float = 60.0                # m, connection length (B_perp unknown), fitted to the U_cd threshold
    v_drift: float = 4.0e5           # m/s at E/p = 3e4 V/(m Torr), fitted to the breakdown delay
    n_seed: float = 1e8              # m^-3
    n_bd: float = 1e16               # m^-3, avalanche -> plasma
    Te_bd: float = 3.0               # eV at the end of the avalanche
    # particles
    fuel_fraction: float = 0.20      # ionizable share of the fill atoms, set by hand to ne_lav ~1e18 at 12 mPa; stage density
                                     # fits 0.14 to 5 shots (4-12 ms) but that is not adopted (calibrate.py, README 2026-11-30)
    tau_fuel: float = 3e-3           # s, NOT USED: gm/plasma.py fills n_e to the target by ionization (microseconds)
    # particle balance (2026-11-30 round 3; dens_model = 1). The interferometry of ~140 Conductor shots shows ne_lav
    # ~1.2e18 2 ms after breakdown, a dip to 0.3-1e18 at 4-10 ms, then a rise with Ip that depends on the Session:
    # 5-12e18 in the early-November Sessions, 1.3-1.7e18 after the late-November bake + glow. Model:
    #   dn_e/dt = S n_e n0 - n_e/tau_p          dn0/dt = -S n_e n0 + R n_e/tau_p + r_w Q        dQ/dt = -r_w Q
    #   n0(start) = fuel_fraction n_fill,  Q(start) = wall_inventory (the Session's wall state),  r_w = k_wall Pohm/10 kW
    dens_model: int = 0              # 0: the fill-to-target model above (until round 3); 1: particle balance
    tau_p: float = 5e-3              # s, particle confinement, fitted (stage density)
    recycling: float = 0.9           # share of the lost ions that come back as neutrals, fitted (stage density)
    k_wall: float = 20.0             # 1/s at 10 kW of ohmic power, wall release rate, fitted (stage density)
    k_wall_exp: float = 1.0          # r_w = k_wall (Pohm / 10 kW)^k_wall_exp, fitted (stage density)
    wall_inventory: float = 0.0      # 1e18 m^-3, releasable wall gas at the start (per Session), fitted (stage density)
    wall_inventory_sigma: float = 0.0  # lognormal spread of wall_inventory between Sessions, fitted (stage density)
    # power balance  W = 1.5 (1 + Ti/Te) n_e e <Te> V,  <Te> = profile * Te0
    ti_ratio: float = 0.3
    profile: float = 0.40
    # tau_E = C_tau * 0.07 n20 a R^2 * (q / q_ref)^q_exp (since 2026-11-30, IMPROVEMENTS item 11: C_tau is tau_E at
    # q_ref, so C_tau and q_exp are nearly independent; before, tau_E = C_tau' 0.07 n20 a R^2 q^q_exp, C_tau' = C_tau q_ref^-q_exp)
    C_tau: float = 4.0               # tau_E at q = q_ref in units of neo-Alcator 0.07 n20 a R^2, fitted (stage plasma)
    C_tau_sigma: float = 0.0         # shot-to-shot lognormal spread of C_tau WITHIN a Session, fitted (stage wall;
                                     # before 2026-11-30 round 3 the spread of stage plasma's per-shot factors)
    C_tau_sigma_session: float = 0.0 # spread of the Session factor (wall state between Sessions), fitted (stage wall);
                                     # added on top of C_tau_sigma when the Session is not known (run_many session=None)
    q_exp: float = 1.0               # exponent of q in tau_E (neo-Alcator: 1), fitted (stage plasma; 2.07 before the particle
                                     # balance, 0.28 with it: the measured density took over what q stood in for)
    q_ref: float = 4.0               # fixed: median q(a) of the calibration shots above half their peak Ip (3.3-5.0, 10-90 %)
    n_exp: float = 1.0               # tau_E ~ (n_e / n_ref)^n_exp (neo-Alcator: 1, the model until round 3), fitted (stage plasma)
    n_ref: float = 1.2e18            # m^-3, fixed: measured ne_lav of the clean-wall flat tops (Sessions 4809-4815);
                                     # with n_exp = 1 the value does not matter
    tau_min: float = 2e-6            # s, floor of tau_E at start-up
    E_ion: float = 30.0              # eV per ionization incl. excitation
    # impurities: Zeff = (1 + f Z^2)/(1 + f Z), line radiation n_e n_Z L_z(Te)
    Z_imp: float = 6.0
    f_imp: float = 0.03              # n_Z/n_e, the wall-condition knob, fitted
    f_imp_sigma: float = 0.35        # shot-to-shot lognormal spread of f_imp, fitted to #55105-#55118 (stage joint since round 3)
                                     # 0D 2026-12-02 (stage joint, spread objective): 1.23 -> 0.37; it set the within-Session
                                     # Ip spread and a third of the q(a) < 2 ends; the failures are now hazard_startup's
    f_imp_sigma_session: float = 0.0  # spread of the Session's f_imp factor (log), from the failure counts of 13 Sessions
                                     # (stage joint, round 3b); drawn when the Session is not known (run_many session_known=False)
                                     # 0D since 2026-12-02: 0 (the Session factors act on hazard_startup); 1D keeps its own
    tau_imp_shot: float = 0.0        # s, 0D: the shot's drawn f_imp excess exp(z) (f_imp_sigma) relaxes to the Session's f_imp
                                     # as exp(-(t - t_start) / tau_imp_shot); 0 = kept for the whole shot. Tried 2026-12-02 and
                                     # left off (0, assumed): 15-20 % failures need the excess to last ~5 ms, which dents the
                                     # survivors' ramp-up (Ip at 20 ms p10 ~4 kA against 5.9 measured; README)
    f_imp_shot_z: float = 0.0        # this shot's drawn log factor on f_imp (set per copy by gm/montecarlo.py; not fitted)
    Lz_peak: float = 3e-31          # W m^3, effective low-Z line radiation, fitted to the repeat set's failures (stage joint)
                                     # 0D 2026-12-02: 1.34e-31 -> 2.7e-32 (stage joint, spread objective): with the failures
                                     # on hazard_startup, burn-through radiation is held by the ramp-up shape and spread only
    Lz_Te: float = 12.0              # eV
    Lz_width: float = 0.9            # in ln(Te)
    # resistance: R_p = (Zeff/3) * 0.854 ohm / Te0^1.5   (KB Spitzer Te0 coefficient, Zeff = 3)
    spitzer_coef: float = 0.854
    li: float = 0.8                  # internal inductance once the current profile has relaxed, assumed
    li0: float = 0.8                 # internal inductance at the plasma start, fitted (stage plasma, 2026-11-30)
    tau_li: float = 3.7e-3           # s, its relaxation time, fitted (KB: resistive time ~3.7 ms)
    # equilibrium and position (crude; no position measurement exists in the Conductor era)
    kappa_iron: float = 1.0          # share of the required B_v the unsaturated core supplies
    kappa_sat: float = 0.0           # share of that support the core keeps when saturated (its magnetization stays),
                                     # fitted (stage position: lets #54785 at 12 kA keep its column; stage joint since round 3)
                                     # 0D 2026-12-02: 0.4 -> 0.5 (joint3b) -> 0.65 (stage joint, spread objective)
    shell_tau: float = 3e-3          # s, copper shell holds the column for about this long
    c_shift: float = 1.6             # radial shift per relative B_v error, in units of a, fitted (stage joint since round 3)
                                     # 0D 2026-12-02: 1.0 -> 1.15 (stage joint, spread objective)
    g_radial_mT: float = 0.25        # mT of B_v per volt of the radial waveform, held at 0.2 by stage position (calibrate.G_RADIAL)
    g_vertical_mT: float = 0.05      # mT of B_r per volt of the vertical waveform, fitted on the camera z (stage camera; ~0)
    br_stray_rel: float = 0.15       # stray B_r as a share of (1-core) x required B_v, fitted on the camera z (stage camera; ~0)
    shift_limit: float = 0.5         # end when the column has lost this share of a
    # termination
    q_hard: float = 2.0              # q(a_eff) below this: disruption
    q_soft: float = 3.0              # hazard rises below this
    hazard_base: float = 3.0         # 1/s, MHD/other disruptions at q >= q_soft, fitted to the repeat set (stage joint)
                                     # 0D 2026-12-02: 3.23 -> 0.72 (stage joint, spread objective)
    hazard_lowq: float = 400.0       # 1/s at q = q_hard, falls linearly to 0 at q_soft
    hazard_startup: float = 0.0      # 1/s, 0D: fast-quench hazard in the first t_hazard_startup of the plasma (once Ip has
                                     # passed 1 kA), fitted to the repeat set's failures (stage joint, 2026-12-02); the
                                     # Session's factor on it comes from the failure counts of 13 Sessions (stage joint)
                                     # 0D 2026-12-02: fitted 30 /s (stage joint, spread objective); Session spread 0.53
    t_hazard_startup: float = 8e-3   # s, assumed: the cached failed shots collapse 4-8 ms after the start (README round 4c/5)
    hazard_startup_sigma_session: float = 0.0  # log spread of the Session's factor on hazard_startup, fitted (stage
                                     # joint); drawn when the Session is not known (run_many session_known=False)
    greenwald_max: float = 1.0
    Ip_end: float = 300.0            # A, plasma counted as gone below this after it once exceeded 1 kA
    # runaway electrons (IMPROVEMENTS item 12, KB physics/runaway-electrons.md): a beam current I_re inside Ip, Dreicer
    # (Connor-Hastie shape) times re_factor plus avalanche, lost with tau_re while the thermal plasma lasts; at the
    # thermal end a beam above re_min carries on with the loss time tau_re_post (the 1.4-1.6 kA tails of #55094, #55118)
    re_factor: float = 0.0           # Dreicer rate multiplier, 0 = off: stage runaway fits ~2e-3-8e-3 to the tails
                                     # but that is NOT adopted (it breaks burn-through, README 2026-11-30)
    tau_re: float = 1.5e-3           # s, RE confinement during the plasma, KB: lost by radial transport after ~1-2 ms
    tau_re_post: float = 0.05        # s, beam loss time after the thermal end, assumed: no decay seen in <= 8 ms of record
    re_min: float = 200.0            # A, smaller beams end with the plasma
    # quench as the core saturates (2026-11-30): the repeats #55105-#55118 that burnt through all ended in a
    # 0.1-0.24 ms quench at a measured flux of 0.168-0.181 V s with 2.5-7 kA still flowing, not in a soft decay.
    # Each shot quenches when the core flux passes phi_quench + phi_quench_w ln(E / ln 2), E ~ Exp(1): a hazard
    # growing as exp(phi / phi_quench_w). Fitted (calibrate.py stage termination, stage joint since round 3) to the
    # repeat set's end times.
    phi_quench: float = 10.0         # V s, median quench flux of the model's core (10 = off)
    phi_quench_w: float = 0.004      # V s, width of the hazard
                                     # 0D 2026-12-02 (stage joint): phi_quench 0.181 -> 0.185 (joint3b) -> 0.175, phi_quench_w
                                     # 0.0104 -> 0.007 (joint3b) -> 0.0086 (spread objective)
    Te_dead: float = 1.5             # eV, radiative collapse
    # 1D plasma (gm/plasma1d.py, 2026-11-30 round 4): cylindrical, flux-surface averaged, circular, large aspect ratio.
    # Current diffusion (enclosed current I(r), Spitzer eta(r)) and electron+ion energy transport T(r); density, neutrals
    # and the wall stay the 0D particle balance with a fixed n_e(r) shape. Breakdown, circuit, position, termination: 0D.
    plasma_model: int = 0            # 0: Plasma0D (gm/plasma.py); 1: Plasma1D
    nr: int = 40                     # radial cells, numerical
    profile_1d: int = 1              # 1D only. 1: T(r) transport; 0: current diffusion under the 0D energy balance with the
                                     # prescribed T(r) = Te0 (1 - x^2)^alpha_T whose volume average is `profile` x Te0
    eta_mult: float = 1.0            # 1D: eta = eta_mult Zeff / (1544 T^1.5) Ohm m, the KB canonical Spitzer form (lnL 12.3,
                                     # N(Z) = 1; KB physics/ohmic-heating-spitzer-te.md); with the alpha = 2 profile it gives
                                     # the 0D spitzer_coef 0.86. Neoclassical trapping would be ~1.2-1.35 (KB), assumed 1
    chi_shape: float = 0.0           # 1D: chi(r) = chi0 (1 + chi_shape (r/a)^2); chi0 is set every step so that the slowest
                                     # conduction mode of these chi(r), n_e(r) shapes decays in tau_E of the 0D scaling
                                     # (flat: chi0 = a^2 / (5.78 tau_E); round 4 used 5.78 for every chi_shape).
                                     # Fitted (stage plasma1d, gm/fitted_1d.json: 8, its upper bound)
    chi_norm: int = 0                # 1D, 1: chi0 set every circuit step so that the steady state of conduction with the present
                                     # ohmic heating profile holds W = tau_E (Pohm - Prad), the 0D meaning of tau_E and what the
                                     # start-up core uses (design-takeaways sec. 5 "normalise on the running W/P"); 0: the slowest
                                     # decay mode (above). Without it W/P jumps ~1.4x at the handover (2026-12-01, Agent B)
    chi_norm_floor: float = 0.25     # chi_norm 1: the conducted part tau - W_edge/P_net is kept above this share of tau, numerical
    Te_edge: float = 3.0            # eV, 1D: T at the limiter radius (boundary condition), assumed (= Te_bd). Stage plasma1d
                                     # holds it: fitted free it runs to 0.3 eV and 75/181 validation shots fail burn-through
    alpha_n: float = 0.0             # 1D: n_e(r) ~ (1 - x^2)^alpha_n, assumed flat (one chord cannot tell; the 0D and KB
                                     # convention); n_e in the traces is the central-chord line average
    j0_width: float = 0.3            # 1D: Gaussian width / a of the current channel at the end of the avalanche, assumed
                                     # (used only with Te_switch = 0)
    # round 4d (docs/research/design-takeaways.md): switched on by the 1D overlay (gm.params.values_1d), off for 0D
    coupling_consistent: int = 0     # 1: the circuit gets R_p - 1/2 dL_i/dt, so its d(L_p I_p)/dt becomes the energy-consistent
                                     # L_p dI_p/dt + 1/2 I_p dL_i/dt (Romero et al., NF 50 (2010) 115002, eqs. 23, 72; read from page images)
    loop_pickup: int = 0             # 1: trace U_loop = what a loop of minor radius b_loop sees, dphi/dt - mu0 R0 (ln(8R0/b) - 2) dIp/dt
                                     # (Romero 2010 sec. 1.6 of docs/research/verified-coupling-radiation.md); U_drive keeps dphi/dt.
                                     # Keep 0: the measured U_loop follows d(phi)/dt through the 20-45 V current quenches, where
                                     # this term would be -20 V (README round 5, calibrate.CIRCUIT_PICKUP)
    b_loop: float = 0.10             # m, minor radius of the U_loop pickup, assumed (KB: not documented, ~vessel r0 0.10 m)
    E_ion_model: int = 0             # 1: energy per ionization E_ion(Te) = 24.1 + 225 / Te^1.34 eV (fit to ADAS PLT/SCD for H at
                                     # 1e18 m^-3, docs/research/atomic-radiation-data.md: 76 eV at 3 eV, 50 at 5, 30 above ~15 eV)
    en_model: int = 0                # 1: electron-neutral collisions in the start-up resistance (Matthiessen):
                                     # R = R_Spitzer (1 + eta_en / eta_Sp), eta_en = m_e n0 sigma_en v_e / (n_e e^2),
                                     # v_e = sqrt(8 e Te / (pi m_e)), eta_Sp = Zeff / (1544 Te^1.5) (2026-12-01, step 2b).
                                     # 0D and the 1D start-up; the 1D profiles after the handover keep Spitzer. Off for 0D
    sigma_en: float = 1e-20          # m^2, electron-neutral momentum-transfer cross-section; nominal 1e-20 (TM-1-MH, sigma_ea
                                     # below 100 eV, docs/research/verified-startup-small.md); fitted in the 1D overlay
    # 2026-12-01 (Agent B, the 1D ramp): en_model 2 makes sigma_en fall with energy above its peak, sigma_en(Te) =
    # sigma_en min(1, en_T / Te)^en_x, so the start-up resistance does not grow as Te^2 toward the handover (with a constant
    # sigma it adds 15 % at the 30 eV handover and 45 % at 60 eV, and the 1D U_loop jumps there). Off (0, 1) for 0D.
    en_T: float = 3.0                # eV, en_model 2: Te below which sigma_en is flat; assumed: the e-H2 momentum-transfer
                                     # cross-section peaks near 2-4 eV electron energy (from memory of the Itikawa-type
                                     # compilations; not checked against a source here)
    en_x: float = 1.0                # en_model 2: slope of the fall, assumed ~1 (sigma_m(e-H2) ~ 1/E from ~5 to ~100 eV, same
                                     # unchecked source)
    en_1d: int = 0                   # 1D, 1: the electron-neutral resistivity also in the profiles after the handover, local
                                     # eta = eta_Sp(T) + m_e n0 sigma_en(T) v_e(T) / (n_e(r) e^2) with the uniform n0 of the
                                     # particle balance; 0: Spitzer only (before 2026-12-01 Agent B)
    li_cont: int = 0                 # 1D, 1: during the start-up the circuit sees the l_i of the profile the handover will make
                                     # from the current 0D state (T of the 0D shape over T(a), I(r) at uniform E), so l_i is
                                     # continuous at the handover; 0: the fixed li_startup (1.30; at the handover it fell to ~0.8)
    Te_switch: float = 30.0         # eV, 1D: the plasma is the 0D one from the avalanche until its central T passes this
                                     # (volume burn-through, past the 12 eV radiation peak), then the profiles take over.
                                     # Assumed (round 4c); 0 = profiles from the avalanche on (round 4)
    # wall state and impurities (round 5, README "Round 5", docs/research/design-takeaways.md sec. 0b). Of the 26 cached short
    # shots, 9 are density-limit collapses, all shots 1-3 of their Session: the gas the wall took up between Sessions
    # raises n_e (and, as water, brings O) until the plasma radiates out. Model: the impurity density n_Zw of wall origin,
    #   dn_Zw/dt = wall_O_ratio r_w Q  (with the wall gas)  + Y n_e / tau_p  (ion outflux, DYON; Y = 0)  - n_Zw / tau_Z,
    # n_Z / n_e = f_imp + n_Zw / n_e in Zeff and the radiation; the first shots of a Session get more wall gas (inv_first).
    imp_model: int = 0               # 1: n_Zw above (the 1D overlay switches it on); 0: f_imp only (until round 4)
    wall_yield: float = 0.0          # Y: impurity atoms released per hydrogen ion lost to the wall (sputtering, DYON), assumed 0:
                                     # at 0.05-0.3 it stalls start-up at 0.1-0.4 kA, which GOLEM does not show (README round 5)
    wall_O_ratio: float = 0.0        # imp_model 1: impurity atoms released with each hydrogen atom of the wall gas (r_w Q of the
                                     # particle balance); 0.5 if all of it were water. Fitted (stage wallgas)
    tau_Z: float = 5e-3              # s, impurity confinement, assumed (a few tau_p; screening at the GOLEM edge unknown)
    inv_first: float = 1.0           # wall gas inventory of the first shot of a Session / the Session's conditioned value; shot k
                                     # gets wall_inventory (1 + (inv_first - 1) exp(-(k - 1) / inv_kc)) (calibrate.shot_params).
                                     # Fitted (stage wallgas, grid): 1.5, the lowest grid value above 1. Measured first-shot
                                     # ne_lav 4-5e18 decays to 1.6-2e18 in 3 shots, but larger factors kill the first shots
                                     # that survived at 5-7e18; most of the failures come from the Session's own inventory
    inv_kc: float = 1.0              # shots, decay of that factor, fitted (stage wallgas, grid: 0.5, the lowest grid value)
    lz_model: int = 0                # 1: non-coronal C/O Lz(Te, n_e tau) and <Z> (gm/radiation.py, ADAS residence-time table of
                                     # docs/research/atomic-radiation-data.md), n_e tau = n_e min(t - t_start, tau_Z);
                                     # 0: the Gaussian Lz_peak, Lz_Te, Lz_width with Z = Z_imp (until round 4)
    Lz_mult: float = 1.0             # lz_model 1: multiplier on the table (1 = ADAS), assumed
    imp_share_O: float = 0.5         # lz_model 1: share of the impurity atoms that are O (the rest C), assumed (the mini
                                     # spectrometers see both; DYON's wall source is O)


@dataclass
class Params:
    machine: Machine = field(default_factory=Machine)
    plasma: Plasma = field(default_factory=Plasma)

    def updated(self, **kw):
        m = {k: v for k, v in kw.items() if hasattr(self.machine, k)}
        p = {k: v for k, v in kw.items() if hasattr(self.plasma, k)}
        unknown = set(kw) - set(m) - set(p)
        if unknown:
            raise KeyError(f"unknown parameter(s) {sorted(unknown)}")
        return Params(replace(self.machine, **m), replace(self.plasma, **p))


FITTED = Path(__file__).with_name("fitted.json")
if os.environ.get("GM_FITTED"):     # 2026-12-01 (Agent B): pin the 0D constants to a copy while gm/fitted.json is being refitted
    FITTED = Path(os.environ["GM_FITTED"])
FITTED_1D = Path(__file__).with_name("fitted_1d.json")     # 1D plasma constants (calibrate.py stage plasma1d), round 4
if os.environ.get("GM_FITTED_1D"):  # 2026-12-01 (Agent B): run a baseline on another 1D overlay while a refit writes this one
    FITTED_1D = Path(os.environ["GM_FITTED_1D"])


def values_1d():
    """Overlay for the 1D plasma: plasma_model 1 plus the values stage plasma1d fitted (none if not run)."""
    vals = {"plasma_model": 1, "coupling_consistent": 1, "loop_pickup": 0, "E_ion_model": 1,
            "lz_model": 1, "imp_model": 1, "en_model": 1,   # loop_pickup 1 in round 4d; off since round 5 (README);
            "chi_norm": 0}                                     # en_model: electron-neutral start-up resistance (step 2b);
                                                              # chi_norm: chi0 from the running W/P (2026-12-01, Agent B), off:
                                                              # refitted with it, held-out Ip was worse (29/72 shots, README).
                                                              # en_model 2, en_1d, li_cont were tried then and left off
    if FITTED_1D.exists():
        vals.update(json.loads(FITTED_1D.read_text())["values"])
    return vals


def default_params(wall="reference", model=0):
    """Nominal values, overlaid with calibrate.py's results when gm/fitted.json exists.
    With the particle balance on (dens_model 1), wall="reference" applies the wall state of the reference Session
    (report "reference_session": the Session of the repeat set #55105-#55118, on which stage joint fits the scatter and
    termination constants): its wall inventory (stage density) and confinement factor (stage plasma). wall="median"
    keeps the median over the Sessions (what a Session of unknown wall state would get at the centre).
    model=1: the 1D plasma with gm/fitted_1d.json on top (its C_tau is the 1D one; the Session factor multiplies it)."""
    p = Params()
    if FITTED.exists():
        data = json.loads(FITTED.read_text())
        p = p.updated(**data["values"])
        rep = data.get("report") or {}
        ref = str(rep.get("reference_session"))
        if wall == "reference" and p.plasma.dens_model == 1 and ref != "None":
            kw = {}
            inv = ((rep.get("density") or {}).get("session_wall_inventory_1e18") or {}).get(ref)
            z = ((rep.get("plasma") or {}).get("log_C_tau_by_session") or {}).get(ref)
            if inv is not None:
                kw["wall_inventory"] = inv
            if z is not None:
                kw["C_tau"] = p.plasma.C_tau * math.exp(z)
            p = p.updated(**kw)
    if model == 1:
        p = p.updated(**values_1d())
    return p
