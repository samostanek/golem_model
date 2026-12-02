"""0D plasma: Townsend avalanche, burn-through, ohmic power balance, position, termination.

One volume-averaged plasma. What each part is calibrated on is in README.md.
"""
import math

from .params import E_CHARGE, K_BOLTZMANN, M_E, MU0
from .radiation import lz_mix

# eta_en / eta_Sp = EN_COEF sigma_en (n0 / n_e) Te^2 / Zeff, with eta_Sp = Zeff / (1544 Te^1.5) (KB Spitzer) and
# eta_en = m_e n0 sigma_en v_e / (n_e e^2), v_e = sqrt(8 e Te / (pi m_e)) (mean speed; Te in eV)
EN_COEF = math.sqrt(8 * E_CHARGE * M_E / math.pi) * 1544.0 / E_CHARGE**2



def sigma_en_of(P, Te):
    """Electron-neutral momentum-transfer cross-section [m^2] at Te [eV]: sigma_en (en_model 1); with en_model 2 it
    falls as (en_T / Te)^en_x above en_T, the shape of the e-H2 / e-H momentum-transfer cross-section above its
    few-eV peak (legacy 1D overlay, 2026-12-01 Agent B)."""
    if P.en_model == 2 and Te > P.en_T:
        return P.sigma_en * (P.en_T / Te) ** P.en_x
    return P.sigma_en


TORR = 133.322
M_E = 9.1093837e-31
EPS0 = 8.8541878128e-12
C_LIGHT = 2.99792458e8


def ionization_rate(Te):
    """Electron-impact ionization of H, m^3/s (Voronov-type fit, good to ~30 %)."""
    if Te < 1.0:
        return 0.0
    U = 13.6 / Te
    return 2.91e-14 * U**0.39 * math.exp(-U) / (0.232 + U)


class Plasma0D:
    def __init__(self, P, m, pressure_mpa, rng=None):
        self.P, self.m = P, m
        self.p_torr = pressure_mpa * 1e-3 / TORR
        self.n_fill = 2 * pressure_mpa * 1e-3 / (K_BOLTZMANN * 295.0)   # H atoms
        self.V = 2 * math.pi**2 * m.R0 * m.a**2
        self.phase = "vacuum"             # vacuum -> avalanche -> plasma -> ended
        self.ln_n = math.log(P.n_seed)
        self.n_e = 0.0
        self.Te = 0.0
        self.W = 0.0
        self.shift_r = 0.0                # radial shift / a
        self.shift_z = 0.0                # vertical shift / a
        self.Ip_peak = 0.0
        self.t_start = None
        self.t_end = None
        self.end_reason = None
        self.rng = rng
        self.phi_star = float("inf")
        self.t_now = 0.0
        self.q = float("inf")
        self.q_nom = float("inf")
        self.zeff = (1 + P.f_imp * P.Z_imp**2) / (1 + P.f_imp * P.Z_imp)
        self.nZw = 0.0                    # impurities released by the wall [m^-3] (imp_model 1)
        self.f_Z = P.f_imp                # n_Z / n_e
        self.Prad = self.Pohm = 0.0
        self.n0 = 0.0                     # neutral H atoms that can be ionized [m^-3] (dens_model 1)
        self.Q = 0.0                      # wall inventory [m^-3] (dens_model 1)
        self.I_re = 0.0                   # runaway current inside Ip [A]
        self.re_jump = False              # set at the thermal end when a beam carries on: simulate drops Ip to I_re
        self.t_re_end = None
        self.ln_post = math.log(P.n_seed) # avalanche after the plasma (item 13): accumulated from the seed
        self.rebreak_margin = 0.0         # max of ln(n/n_seed) / ln(n_bd/n_seed) after the end; >= 1: breaks down again
        self.t_rebreak = None

    # --- helpers -----------------------------------------------------------
    def a_eff(self):
        return self.m.a * max(1.0 - math.hypot(self.shift_r, self.shift_z), 0.05)

    def _area_factor(self):
        """(a / a_eff)^2 with aeff_model 1 (the current channel's cross-section), else 1."""
        if self.P.aeff_model != 1:
            return 1.0
        return (self.m.a / self.a_eff()) ** 2

    def resistance(self):
        """Loop resistance [ohm] from Spitzer, scaled from the KB's Te0 formula (Zeff = 3)."""
        Te = max(self.Te, 0.5)
        # aeff_model 0: nominal radius (a displaced column keeps its current channel; the shift only matters through q at
        # the limiter and the end criterion). aeff_model 1: the channel is the column inside the limiter, radius a_eff
        R = self.P.spitzer_coef * (self.zeff / 3.0) / Te**1.5 * self._area_factor()
        if self.P.en_model >= 1 and self.n_e > 0:
            R *= 1.0 + EN_COEF * sigma_en_of(self.P, Te) * self.n0 / self.n_e * Te * Te / self.zeff
        return min(R, 5.0)

    def loop_resistance(self, Ip):
        """Resistance the circuit sees: the thermal resistance acts on Ip - I_re only (runaways carry current freely)."""
        R = self.resistance()
        if self.I_re > 0 and abs(Ip) > 1.0:
            return R * max(1.0 - self.I_re / abs(Ip), 0.05)
        return R

    def li_now(self):
        """Internal inductance: from li0 at the plasma start toward li with the time constant tau_li."""
        P = self.P
        if self.t_start is None or P.tau_li <= 0:
            return P.li
        return P.li + (P.li0 - P.li) * math.exp(-max(self.t_now - self.t_start, 0.0) / P.tau_li)

    def inductance(self):
        a = self.m.a
        return MU0 * self.m.R0 * (math.log(8 * self.m.R0 / a) - 2 + self.li_now() / 2)

    def _end(self, t, reason):
        self.t_end = t
        self.end_reason = reason
        if self.I_re > self.P.re_min and not reason.startswith("current decayed"):
            self.phase = "runaway"        # the thermal plasma is gone, the beam carries on (simulate drops Ip to I_re)
            self.re_jump = True
        else:
            self.phase = "ended"
            self.I_re = 0.0

    def _avalanche_rate(self, E, Bt):
        """Townsend growth rate of ln(n) [1/s] at field E [V/m]; None when no avalanche can run."""
        P = self.P
        if E <= 0 or Bt < 0.02 or self.p_torr <= 0:
            return None
        alpha = P.townsend_A * self.p_torr * math.exp(-P.townsend_B * self.p_torr / E)
        v_d = P.v_drift * math.sqrt((E / self.p_torr) / 3e4)
        return v_d * (alpha - 1 / P.L_c)

    def _runaways(self, h, U_loop, Ip):
        """Advance I_re by h: Dreicer (Connor-Hastie shape, E/E_D capped at 1) x re_factor, avalanche, loss tau_re."""
        P, m = self.P, self.m
        n, Te = self.n_e, max(self.Te, 1.0)
        E = abs(U_loop) / (2 * math.pi * m.R0)
        if n <= 0 or E <= 0:
            return
        lnL = max(24.0 - math.log(math.sqrt(n * 1e-6) / Te), 5.0)
        E_D = 2.61e-17 * n * lnL / Te                                   # V/m, KB physics/runaway-electrons.md
        eps = min(E / E_D, 1.0)                                         # beyond 1: slide-away, the rate as a trend (KB)
        Z = self.zeff
        v_te = math.sqrt(2 * Te * E_CHARGE / M_E)
        nu_ee = n * E_CHARGE**4 * lnL / (4 * math.pi * EPS0**2 * M_E**2 * v_te**3)
        shape = eps ** (-3 * (1 + Z) / 16) * math.exp(-1 / (4 * eps) - math.sqrt((1 + Z) / eps)) if eps > 1e-3 else 0.0
        G = P.re_factor * 0.35 * n * nu_ee * shape * E_CHARGE * C_LIGHT * math.pi * m.a**2      # A/s
        E_c = E_D * Te / 511e3
        g_av = E_CHARGE * E / (M_E * C_LIGHT * lnL) * math.sqrt(math.pi / (3 * (Z + 5))) if E > E_c else 0.0
        den = 1 + h / P.tau_re - h * g_av
        self.I_re = min(max((self.I_re + h * G) / max(den, 0.1), 0.0), 0.95 * abs(Ip))

    # --- one step ------------------------------------------------------------
    def step(self, t, h, U_loop, Ip, Bt, core_ratio, B_coil_r, B_coil_z, phi=0.0):
        """core_ratio: unsaturated share of the core permeance (1 = linear, 0 = saturated).
        B_coil_r / B_coil_z: vertical / radial field of the stabilization coils [T]. phi: core flux [V s]."""
        P, m = self.P, self.m
        self.t_now = t
        if self.phase == "runaway":                      # beam only: its current is the circuit's Ip
            self.I_re = abs(Ip)
            if abs(Ip) < P.Ip_end:
                self.phase, self.t_re_end, self.I_re = "ended", t, 0.0
            return
        if self.phase == "ended":                        # item 13: would the gas break down again?
            g = self._avalanche_rate(abs(U_loop) / (2 * math.pi * m.R0), Bt)
            if g is not None:
                ln0 = math.log(P.n_seed)
                self.ln_post = max(self.ln_post + g * h, ln0)
                self.rebreak_margin = max(self.rebreak_margin, (self.ln_post - ln0) / (math.log(P.n_bd) - ln0))
                if self.rebreak_margin >= 1 and self.t_rebreak is None:
                    self.t_rebreak = t
            return
        if self.phase in ("vacuum", "avalanche"):
            g = self._avalanche_rate(abs(U_loop) / (2 * math.pi * m.R0), Bt)
            if g is None:
                return
            self.phase = "avalanche"
            self.ln_n = max(self.ln_n + g * h, math.log(P.n_seed))
            if self.ln_n >= math.log(P.n_bd):
                self.phase = "plasma"
                self.t_start = t
                # flux-quench threshold of this shot: a hazard that grows as exp(phi / phi_quench_w) gives a
                # Gumbel-distributed quench flux; the nominal run (no rng) quenches at its median phi_quench
                E = self.rng.exponential() if self.rng is not None else math.log(2)
                self.phi_star = P.phi_quench + P.phi_quench_w * math.log(E / math.log(2))
                self._start_plasma(Ip)
            return

        # ---- plasma phase ----
        self.Ip_peak = max(self.Ip_peak, Ip)
        a = m.a
        Ipa = max(abs(Ip), 1.0)
        self.q_nom = 2 * math.pi * a**2 * Bt / (MU0 * m.R0 * Ipa)          # confinement uses this
        self.q = self.q_nom * (self.a_eff() / a)**2                          # edge q at the limiter
        if P.f_imp_shot_z != 0.0 and P.lz_model == 0 and P.imp_model == 0:
            # 0D only (2026-12-02): this shot's impurity excess at breakdown, exp(z), relaxing to the Session's f_imp
            # with tau_imp_shot (0: kept for the whole shot, the model until 2026-12-01)
            g = math.exp(-max(t - self.t_start, 0.0) / P.tau_imp_shot) if P.tau_imp_shot > 0 else 1.0
            self.f_Z = P.f_imp * math.exp(P.f_imp_shot_z * g)
            self.zeff = (1 + self.f_Z * P.Z_imp**2) / (1 + self.f_Z * P.Z_imp)
        self._core(h, Ip, Bt)

        if P.re_factor > 0:
            self._runaways(h, U_loop, Ip)
        self._equilibrium_and_end(t, h, Ip, core_ratio, B_coil_r, B_coil_z, phi)

    def _start_plasma(self, Ip):
        """State at the end of the avalanche."""
        P = self.P
        self.n_e = P.n_bd
        self.n0 = P.fuel_fraction * self.n_fill
        self.Q = P.wall_inventory * 1e18
        self.Te = P.Te_bd
        self.W = self._w_of(self.Te)

    def _core(self, h, Ip, Bt):
        """Energy and particle balance over one circuit step h (0D)."""
        P, m = self.P, self.m
        n_inv = P.fuel_fraction * self.n_fill
        a = m.a
        # start-up is stiff (heating and ionization times of ~1 us): sub-cycle with
        # steps that change W and n_e by at most ~10 %, confinement loss implicit
        exp, log = math.exp, math.log
        tau_per_n = P.C_tau * 0.07 * 1e-20 * a * m.R0**2 * (max(self.q_nom, 0.5) / P.q_ref)**P.q_exp   # tau_E / n_e
        n_exp, n_ref = P.n_exp, P.n_ref
        balance = P.dens_model == 1
        n0, Q = self.n0, self.Q
        inv_tau_p, R_rec, k_w, k_we = 1.0 / P.tau_p, P.recycling, P.k_wall, P.k_wall_exp
        area = self._area_factor()                           # aeff_model 1: the column's cross-section
        r_coef = P.spitzer_coef * (self.zeff / 3.0) * area
        Pohm_I2 = (abs(Ip) - self.I_re) ** 2                 # the thermal electrons carry Ip - I_re
        rad_coef = self.f_Z * P.Lz_peak * self.V
        inv_Lz_Te, inv_Lz_w = 1.0 / P.Lz_Te, 1.0 / P.Lz_width
        imp_wall = P.imp_model == 1                          # wall impurity source (round 5)
        Yw, inv_tau_Z, Z, Z2, nZw = P.wall_yield, 1.0 / P.tau_Z, P.Z_imp, P.Z_imp**2, self.nZw
        r_base, rad_base = P.spitzer_coef / 3.0 * area, P.Lz_peak * self.V
        lz_tab = P.lz_model == 1                             # non-coronal C/O table (round 5)
        if lz_tab:
            age = max(self.t_now - (self.t_start if self.t_start is not None else self.t_now), 1e-6)
            ne_tau = self.n_e * min(age, P.tau_Z)
            rad_base, share_O = P.Lz_mult * self.V, P.imp_share_O
        ion_coef = P.E_ion * E_CHARGE * self.V
        e_ion_model = P.E_ion_model == 1
        en_on, en_k, zeff = P.en_model >= 1, EN_COEF * P.sigma_en, self.zeff
        en_T, en_x = (P.en_T, P.en_x) if P.en_model == 2 else (0.0, 0.0)   # en_model 2: sigma_en(Te) (legacy 1D overlay)
        Te_of_W = 1.0 / (1.5 * (1 + P.ti_ratio) * E_CHARGE * P.profile * self.V)               # Te = W / n_e * this
        tau_min, Te_dead = P.tau_min, P.Te_dead
        W, n_e, Te = self.W, self.n_e, self.Te
        t_left, k = h, 0
        while t_left > 0 and k < 400:
            k += 1
            if not balance:
                n0 = n_inv - n_e if n_inv > n_e else 0.0
            if Te < 1.0:                                                       # ionization_rate, inlined
                S = 0.0
            else:
                U = 13.6 / Te
                S = 2.91e-14 * U**0.39 * exp(-U) / (0.232 + U)
            G_ion = S * n_e * n0
            if imp_wall or lz_tab:
                f = P.f_imp + nZw / n_e
                if lz_tab:
                    lz, zb = lz_mix(Te, ne_tau, share_O)
                    zeff = (1 + f * zb * zb) / (1 + f * zb)
                    r_coef, rad_coef = r_base * zeff, f * rad_base * float(lz)
                else:
                    zeff = (1 + f * Z2) / (1 + f * Z)
                    r_coef, rad_coef = r_base * zeff, f * rad_base
            tau = tau_per_n * n_e if n_exp == 1.0 else tau_per_n * n_ref * (n_e / n_ref) ** n_exp
            if tau < tau_min:
                tau = tau_min
            Te_r = max(Te, 0.5)
            if en_on:                                                          # electron-neutral collisions (step 2b)
                ek = en_k * (en_T / Te_r) ** en_x if Te_r > en_T else en_k
                Pohm = min(r_coef / Te_r**1.5 * (1.0 + ek * n0 / n_e * Te_r * Te_r / zeff), 5.0) * Pohm_I2
            else:
                Pohm = min(r_coef / Te_r**1.5, 5.0) * Pohm_I2                  # resistance(), inlined
            if lz_tab:
                Prad = n_e * n_e * rad_coef
            else:
                x = log(max(Te, 0.1) * inv_Lz_Te) * inv_Lz_w
                Prad = n_e * n_e * rad_coef * exp(-0.5 * x * x)
            if e_ion_model:                                                    # E_ion(Te), round 4d
                ion_coef = (24.1 + 225.0 / max(Te, 1.0) ** 1.34) * E_CHARGE * self.V
            src = Pohm - Prad - ion_coef * G_ion
            rate = abs(src) / max(W, 1e-12) + 1.0 / tau + S * n0
            if balance:
                r_w = k_w * (Pohm * 1e-4) ** k_we if Pohm > 0 else 0.0
                rate += S * n_e + inv_tau_p + r_w
            dt = min(t_left, 0.1 / rate) if rate > 0 else t_left
            W = max((W + src * dt) / (1 + dt / tau), 0.0)
            if imp_wall:                      # wall source from the ion outflux, loss implicit
                nZw = (nZw + Yw * n_e * inv_tau_p * dt) / (1 + dt * inv_tau_Z)
            if balance:                       # particle balance: conservative; loss and release implicit, ionization explicit
                rel = r_w * Q * dt / (1 + r_w * dt)
                if imp_wall:
                    nZw += P.wall_O_ratio * rel                  # impurities that come off with the wall gas
                ion = min(G_ion * dt, n0)
                n_new = (n_e + ion) / (1 + dt * inv_tau_p)
                n0 += R_rec * (n_e + ion - n_new) + rel - ion
                Q -= rel
                n_e = max(n_new, 1e14)
            else:
                n_e = min(n_e + G_ion * dt / (1 + S * n_e * dt), n_inv)
            Te = W / n_e * Te_of_W
            t_left -= dt
            if Te < Te_dead:
                break
        self.W, self.n_e, self.Te, self.Pohm, self.Prad = W, n_e, Te, Pohm, Prad
        self.n0, self.Q = n0, Q
        if imp_wall or lz_tab:
            self.nZw = nZw
            self.f_Z = P.f_imp + nZw / n_e
            if lz_tab:
                zb = float(lz_mix(Te, ne_tau, share_O)[1])
                self.zeff = (1 + self.f_Z * zb * zb) / (1 + self.f_Z * zb)
            else:
                self.zeff = (1 + self.f_Z * Z2) / (1 + self.f_Z * Z)

    def _equilibrium_and_end(self, t, h, Ip, core_ratio, B_coil_r, B_coil_z, phi):
        P, m = self.P, self.m
        Ipa = max(abs(Ip), 1.0)
        # equilibrium: required vertical field vs core + coils, relaxed through the shell
        if Ipa > 200:
            B_theta = MU0 * Ipa / (2 * math.pi * m.a)
            beta_p = (self.W / (1.5 * self.V)) / (B_theta**2 / (2 * MU0))
            Bv_req = MU0 * Ipa / (4 * math.pi * m.R0) * (math.log(8 * m.R0 / m.a) + beta_p + self.li_now() / 2 - 1.5)
            Bv_pass = P.kappa_iron * (P.kappa_sat + (1 - P.kappa_sat) * core_ratio) * Bv_req   # iron's share, part kept saturated
            eps_r = max(-2.0, min(2.0, (Bv_req - Bv_pass - B_coil_r) / Bv_req))
            Br_stray = P.br_stray_rel * (1 - core_ratio) * Bv_req
            eps_z = max(-2.0, min(2.0, (Br_stray + B_coil_z) / Bv_req))
            k = h / P.shell_tau
            self.shift_r += k * (P.c_shift * eps_r - self.shift_r)
            self.shift_z += k * (P.c_shift * eps_z - self.shift_z)

        # termination
        n_G = abs(Ip) / 1e6 / (math.pi * m.a**2) * 1e20
        if self.Ip_peak > 1000 and abs(Ip) < P.Ip_end:
            self._end(t, "current decayed (flux or voltage exhausted)")
        elif self.Ip_peak > 1000 and phi >= self.phi_star:
            self._end(t, "quench as the core saturates (flux exhausted)")
        elif self.Te < P.Te_dead:
            self._end(t, "radiative collapse (burn-through failed)")
        elif self.Ip_peak > 1000 and self.q < P.q_hard:
            self._end(t, f"q(a) < {P.q_hard}")
        elif math.hypot(self.shift_r, self.shift_z) > P.shift_limit:
            self._end(t, "position lost (column on the limiter)")
        elif self.Ip_peak > 1000 and self.n_e > P.greenwald_max * n_G:
            self._end(t, "density limit")
        elif self.rng is not None and self.Ip_peak > 1000:
            lam = P.hazard_base + P.hazard_lowq * max(0.0, min(1.0, (P.q_soft - self.q) / (P.q_soft - P.q_hard)))
            # 0D (2026-12-02): the fast quench of the ramp-up (README round 5: 15 of 26 failed shots collapse at 1-3 kA
            # within 8 ms of the start, mechanism not identified) as a hazard over the first t_hazard_startup
            su = P.hazard_startup if t - self.t_start < P.t_hazard_startup else 0.0
            if self.rng.random() < (lam + su) * h:
                self._end(t, "fast quench in the ramp-up (random)" if su > 0 else "MHD disruption (random)")

    def _w_of(self, Te):
        return 1.5 * (1 + self.P.ti_ratio) * self.n_e * E_CHARGE * self.P.profile * Te * self.V
