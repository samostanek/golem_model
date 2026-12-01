"""1D plasma: current diffusion and energy transport across the minor radius.

Cylinder of radius a and length 2 pi R0, circular, flux-surface averaged (large aspect ratio). On nr cells:

  enclosed current I(r)   dI/dt = (2 pi r / mu0) dE/dr,  E = eta j,  j = dI/dA,  I(a) = Ip - I_re (circuit)
  temperature T(r)        d(c T)/dt = (1/r) d/dr (r c chi dT/dr) + eta j^2 - P_rad - P_ion,  T(a) = Te_edge
                          c = 1.5 (1 + Ti/Te) n_e e   (ions ride along as in the 0D model)
  eta = eta_mult Zeff / (1544 T^1.5)   (KB canonical Spitzer; Zeff flat)
  P_rad = n_e^2 f_imp Lz(T),  P_ion = E_ion e S(T) n_e n0   (local; neutrals uniform: their mean free path > a)

Density, neutrals and the wall keep the 0D particle balance (gm/plasma.py) for the volume average, with
n_e(r) ~ (1 - x^2)^alpha_n. chi0 is set every step so that the slowest conduction mode (of the actual chi(r) and
n_e(r) shapes, computed once) decays in the 0D model's tau_E (C_tau, n_exp, q_exp keep their meaning).

Start-up (Te_switch > 0, round 4c): from the end of the avalanche until the central temperature passes Te_switch the
plasma is the 0D one (Plasma0D._core: volume-averaged burn-through, its radiation barrier and its failures; the circuit
sees its resistance and the l_i of the relaxed profile). Then the profiles take over: T(r) with the 0D shape and the 0D
stored energy, I(r) relaxed (uniform E), since at these temperatures the current diffuses in microseconds. The circuit sees R = P_ohm / I^2 and L = mu0 R0 (ln(8R0/a) - 2 + l_i/2)
with l_i from B_theta(r). Breakdown, position, termination and runaways are those of Plasma0D.

Written for a later JAX port: the per-step physics is array code (np.where, no branches on cell values). The
sub-cycle is adaptive, as in the 0D model (a lax.while_loop later), and the tridiagonal solves go through one helper.
"""
import math

import numpy as np
from scipy.linalg.lapack import dgtsv

from .params import E_CHARGE, MU0
from .plasma import EN_COEF, Plasma0D
from .radiation import lz_mix

ETA_SPITZER = 1.0 / 1544.0          # Ohm m eV^1.5 per unit Zeff (KB physics/ohmic-heating-spitzer-te.md)
J01_SQ = 2.405**2                    # first zero of J0, squared: slowest diffusion mode of a cylinder, rate j01^2 chi / a^2


def tridiag(lower, diag, upper, rhs):
    """Solve a tridiagonal system; lower[0] and upper[-1] are ignored (LAPACK dgtsv; a Thomas scan in JAX later)."""
    x = dgtsv(lower[1:], diag, upper[:-1], rhs)[3]
    return x


def ionization_rate_v(T):
    """Vectorized gm.plasma.ionization_rate (m^3/s)."""
    Tc = np.maximum(T, 1.0)
    U = 13.6 / Tc
    return np.where(T < 1.0, 0.0, 2.91e-14 * U**0.39 * np.exp(-U) / (0.232 + U))


class Plasma1D(Plasma0D):
    def __init__(self, P, m, pressure_mpa, rng=None):
        super().__init__(P, m, pressure_mpa, rng)
        N = int(P.nr)
        a = m.a
        self.N = N
        self.dr = dr = a / N
        i = np.arange(N)
        self.rc = (i + 0.5) * dr                         # cell centres
        self.rf = (i + 1) * dr                           # outer faces; rf[-1] = a
        self.A = math.pi * dr**2 * (2 * i + 1)           # cell areas
        self.A_tot = math.pi * a**2
        self.L_tor = 2 * math.pi * m.R0
        self.g_f = 2 * math.pi * self.rf[:-1] / (MU0 * dr)          # internal faces
        x = self.rc / a
        gn = (1 - x**2) ** P.alpha_n if P.alpha_n > 0 else np.ones(N)
        self.gn = gn / (np.sum(gn * self.A) / self.A_tot)            # volume average 1
        self.line_factor = float(np.sum(self.gn) * dr / a)         # line average / volume average (central chord)
        self.alpha_T = 1.0 / P.profile - 1.0                       # (1 - x^2)^alpha has volume average profile
        self.T = np.zeros(N)
        self.I = np.zeros(N)                                       # enclosed current at rf
        self.j = np.zeros(N)
        self.eta = np.zeros(N)
        self.n_vol = 0.0
        self.li = P.li
        self.q0 = float("nan")
        self.Te_avg = 0.0
        self.U_a = 0.0                                             # loop voltage at the plasma surface (1D)
        self.R_eff = 5.0
        self.zeff_r = None                                         # local Zeff (lz_model 1)
        self.mu_cond = self._slowest_mode_rate()                  # 1/s per (m^2/s) of chi0
        self.in_startup = False
        self.t_switch = None
        self.li_startup = math.log(1.65 + 0.89 * 1.5 * self.alpha_T)   # relaxed j ~ T^1.5 (IAEA-FP PDF 259)
        self._li_ho = (None, self.li_startup)                      # li_cont 1: cache (t, l_i)

    def _slowest_mode_rate(self):
        """Decay rate of the slowest conduction mode for chi0 = 1 m^2/s with chi_shape and the n_e(r) shape, T(a) = 0
        (cylinder, flat: 2.405^2 / a^2)."""
        N, A, a, rf, dr = self.N, self.A, self.m.a, self.rf, self.dr
        c = self.gn
        chi_f = 1 + self.P.chi_shape * (rf / a) ** 2
        K = 0.5 * (c[:-1] + c[1:]) * chi_f[:-1] * 2 * math.pi * rf[:-1] / dr
        Ka = c[-1] * chi_f[-1] * 2 * math.pi * a / (0.5 * dr)
        M = np.zeros((N, N))
        for i in range(N - 1):
            M[i, i] += K[i] / A[i]; M[i, i + 1] -= K[i] / A[i]
            M[i + 1, i + 1] += K[i] / A[i + 1]; M[i + 1, i] -= K[i] / A[i + 1]
        M[-1, -1] += Ka / A[-1]
        M = M / c[:, None]
        return float(np.min(np.linalg.eigvals(M).real))

    # --- profiles ------------------------------------------------------------
    def _start_plasma(self, Ip):
        P = self.P
        super()._start_plasma(Ip)
        self.n_vol = self.n_e / self.line_factor
        x = self.rc / self.m.a
        self.T = P.Te_edge + (P.Te_bd - P.Te_edge) * (1 - x**2)
        w = P.j0_width * self.m.a
        shape = 1 - np.exp(-(self.rf / w) ** 2)
        self.I = abs(Ip) * shape / shape[-1]
        self._derived(abs(Ip))
        if P.Te_switch > 0:
            self.in_startup = True
            self.n_e = P.n_bd
            self.Te = P.Te_bd
            self.W = Plasma0D._w_of(self, self.Te)

    def _handover(self, Ith):
        """End of the 0D start-up: T(r) of the 0D shape with the 0D stored energy, I(r) relaxed (uniform E)."""
        P = self.P
        self.in_startup = False
        self.t_switch = self.t_now
        self.n_vol = self.n_e / self.line_factor
        self.T = self._handover_T()
        g = self.A / self._eta(self.T, self.n0, self.n_vol)
        self.I = Ith * np.cumsum(g) / np.sum(g)
        self._derived(Ith)

    def _handover_T(self):
        """T(r) at the handover: the 0D shape over T(a) = Te_edge with the 0D <T>."""
        P = self.P
        x2 = (self.rc / self.m.a) ** 2
        T_avg = P.profile * self.Te                                     # the 0D <T>
        T0 = P.Te_edge + max(T_avg - P.Te_edge, 0.0) / P.profile
        return P.Te_edge + (T0 - P.Te_edge) * (1 - x2) ** self.alpha_T

    def _li_of_I(self, I):
        B = I / self.rf
        return float(2.0 / self.m.a**2 * np.sum(B**2 * self.rf) * self.dr / B[-1]**2)

    def _li_handover(self):
        """li_cont 1: l_i of the profile the handover would make now (cached per time step)."""
        if self._li_ho[0] != self.t_now:
            T = self._handover_T()
            g = self.A / self._eta(T, self.n0, self.n_e / self.line_factor)
            self._li_ho = (self.t_now, self._li_of_I(np.cumsum(g)))
        return self._li_ho[1]

    def _eta(self, T, n0=0.0, n_vol=0.0):
        z = self.zeff if self.zeff_r is None else self.zeff_r                 # local Zeff with lz_model 1
        P = self.P
        Tc = np.maximum(T, 0.5)
        eta = P.eta_mult * ETA_SPITZER * z / Tc ** 1.5
        if P.en_1d and P.en_model >= 1 and n_vol > 0:                        # electron-neutral collisions (en_1d 1)
            sig = P.sigma_en * (np.where(Tc > P.en_T, (P.en_T / Tc) ** P.en_x, 1.0) if P.en_model == 2 else 1.0)
            eta = eta + EN_COEF * ETA_SPITZER * sig * n0 / (n_vol * self.gn) * np.sqrt(Tc)
        return np.minimum(eta, 0.05)

    def _c(self, n_vol):
        return 1.5 * (1 + self.P.ti_ratio) * E_CHARGE * n_vol * self.gn

    def _derived(self, Ith):
        """li, q0, W, Te0, <Te>, R_eff and the surface voltage from the current profiles."""
        A, L = self.A, self.L_tor
        Iin = np.concatenate(([0.0], self.I[:-1]))
        self.j = (self.I - Iin) / A
        self.eta = self._eta(self.T, self.n0, self.n_vol)
        B = MU0 * self.I / (2 * math.pi * self.rf)
        Ba = MU0 * max(Ith, 1.0) / (2 * math.pi * self.m.a)
        self.li = float(2.0 / self.m.a**2 * np.sum(B**2 * self.rf) * self.dr / Ba**2) if Ith > 1.0 else self.P.li
        self.Pohm = float(np.sum(self.eta * self.j**2 * A) * L)
        self.R_eff = min(self.Pohm / Ith**2, 5.0) if Ith > 1.0 else 5.0
        self.U_a = float(self.eta[-1] * self.j[-1] * L)
        self.Te = float(self.T[0])
        self.Te_avg = float(np.sum(self.T * A) / self.A_tot)
        self.W = float(np.sum(self._c(self.n_vol) * self.T * A) * L)
        self.n_e = self.n_vol * self.line_factor

    def resistance(self):
        return Plasma0D.resistance(self) if self.in_startup else self.R_eff

    def li_now(self):
        if self.t_start is None:
            return self.P.li
        if self.in_startup:
            return self._li_handover() if self.P.li_cont else self.li_startup
        return self.li

    def _w_of(self, Te):
        return 1.5 * (1 + self.P.ti_ratio) * self.n_e * E_CHARGE * self.P.profile * Te * self.V

    # --- one circuit step -----------------------------------------------------
    def _core(self, h, Ip, Bt):
        P, m = self.P, self.m
        a, N, A, L = m.a, self.N, self.A, self.L_tor
        Ith = max(abs(Ip) - self.I_re, 0.0)
        if self.in_startup:                                                   # 0D burn-through
            Plasma0D._core(self, h, Ip, Bt)
            self.Te_avg = P.profile * self.Te
            self.U_a = Plasma0D.resistance(self) * Ith
            self.Bt = max(Bt, 1e-3)
            if self.Te >= P.Te_switch:
                self._handover(Ith)
            return
        exp = np.exp
        # confinement of the 0D scaling, with the line-averaged density it was fitted on
        tau_per_n = P.C_tau * 0.07 * 1e-20 * a * m.R0**2 * (max(self.q_nom, 0.5) / P.q_ref)**P.q_exp
        n_line = self.n_vol * self.line_factor
        tau = tau_per_n * n_line if P.n_exp == 1.0 else tau_per_n * P.n_ref * (n_line / P.n_ref) ** P.n_exp
        tau = max(tau, P.tau_min)
        chi0 = 1.0 / (self.mu_cond * tau)
        if P.chi_norm == 1 and P.profile_1d == 1:                             # W / P = tau_E, as the 0D core (Agent B)
            chi0 = self._chi0_running(tau)
        chi_f = chi0 * (1 + P.chi_shape * (self.rf / a) ** 2)                 # at the outer faces
        balance = P.dens_model == 1
        n_inv = P.fuel_fraction * self.n_fill
        inv_tau_p, R_rec, k_w, k_we = 1.0 / P.tau_p, P.recycling, P.k_wall, P.k_wall_exp
        rad_coef = self.f_Z * P.Lz_peak
        imp_wall = P.imp_model == 1                                          # wall impurity source (round 5)
        Yw, inv_tau_Z, Z, Z2, nZw = P.wall_yield, 1.0 / P.tau_Z, P.Z_imp, P.Z_imp**2, self.nZw
        lz_tab = P.lz_model == 1                                             # non-coronal C/O table (round 5)
        if lz_tab:
            age = max(self.t_now - self.t_start, 1e-6)
            ne_tau = self.n_vol * min(age, P.tau_Z)
        inv_Lz_Te, inv_Lz_w = 1.0 / P.Lz_Te, 1.0 / P.Lz_width
        ion_coef = P.E_ion * E_CHARGE
        transport = P.profile_1d == 1
        x2 = (self.rc / a) ** 2
        shapeT = (1 - x2) ** self.alpha_T
        T, I, n_vol, n0, Q = self.T, self.I, self.n_vol, self.n0, self.Q
        W0 = None
        if not transport:                                                     # the 0D energy content
            W0 = self.W
            cW = 1.5 * (1 + P.ti_ratio) * E_CHARGE * P.profile * self.V        # W = cW n_vol Te0
        t_left, k = h, 0
        Pohm_tot = Prad_tot = 0.0
        while t_left > 0 and k < 400:
            k += 1
            if not balance:
                n0 = n_inv - n_vol if n_inv > n_vol else 0.0
            ne = n_vol * self.gn
            if lz_tab:                                                        # flat n_Z / n_e, local <Z>
                f = P.f_imp + nZw / n_vol
                lz, zb = lz_mix(T, ne_tau, P.imp_share_O)
                self.zeff_r = (1 + f * zb * zb) / (1 + f * zb)
                self.zeff = float(np.sum(self.zeff_r * A)) / self.A_tot
            elif imp_wall:                                                    # flat n_Z / n_e
                f = P.f_imp + nZw / n_vol
                self.zeff = (1 + f * Z2) / (1 + f * Z)
                rad_coef = f * P.Lz_peak
            eta = self._eta(T, n0, n_vol)
            S = ionization_rate_v(T)
            G = S * ne * n0                                                   # ionizations / m^3 s
            if lz_tab:
                prad = ne * ne * (f * P.Lz_mult) * lz
            else:
                xl = np.log(np.maximum(T, 0.1) * inv_Lz_Te) * inv_Lz_w
                prad = ne * ne * rad_coef * exp(-0.5 * xl * xl)
            pion = (24.1 + 225.0 / np.maximum(T, 1.0) ** 1.34) * E_CHARGE * G if P.E_ion_model == 1 else ion_coef * G
            Iin = np.concatenate(([0.0], I[:-1]))
            j = (I - Iin) / A
            pohm = eta * j * j
            c = self._c(n_vol)
            w = np.maximum(c * T, 1e-30)
            G_avg = float(np.sum(G * A)) / self.A_tot
            Pohm_now = float(np.sum(pohm * A)) * L
            # step limit: ~10 % change of the stored energy and of the particle inventories; conduction is implicit
            W_now = float(np.sum(w * A)) * L
            rate = abs(Pohm_now - float(np.sum((prad + pion) * A)) * L) / max(W_now, 1e-12) + float(np.max(S)) * n0
            if not transport:
                rate += 1.0 / tau
            if balance:
                r_w = k_w * (Pohm_now * 1e-4) ** k_we if Pohm_now > 0 else 0.0
                rate += inv_tau_p + r_w            # ionization is implicit in n0 below, so S n_e does not limit dt
            dt = min(t_left, 0.1 / rate) if rate > 0 else t_left

            I = self._diffuse_current(I, eta, Ith, dt)
            Iin = np.concatenate(([0.0], I[:-1]))
            j = (I - Iin) / A
            pohm = eta * j * j

            # particles (volume averages, as Plasma0D): conservative, loss and release implicit
            if balance:
                rel = r_w * Q * dt / (1 + r_w * dt)
                if imp_wall:
                    nZw += P.wall_O_ratio * rel                  # impurities that come off with the wall gas
                ion = G_avg * dt / (1 + G_avg / max(n0, 1.0) * dt)           # implicit in n0: ion < n0
                n_new = (n_vol + ion) / (1 + dt * inv_tau_p)
                n0 += R_rec * (n_vol + ion - n_new) + rel - ion
                Q -= rel
                n_new = max(n_new, 1e14)
            else:
                Sv = G_avg / max(n0, 1.0) / max(n_vol, 1.0)                   # effective <S n_e> / n_vol
                n_new = min(n_vol + G_avg * dt / (1 + Sv * n_vol * dt), n_inv)
            if imp_wall:
                nZw = (nZw + Yw * n_vol * inv_tau_p * dt) / (1 + dt * inv_tau_Z)
            c_new = self._c(n_new)

            if transport:
                # energy, implicit conduction, losses Patankar-implicit (positive), ohmic explicit
                loss = (prad + pion) / np.maximum(T, 0.5)                       # W / m^3 / eV
                T = self._conduct(T, c, c_new, chi_f, pohm, loss, dt, P.Te_edge)
            else:
                Pohm_v = float(np.sum(pohm * A)) * L
                Prad_v = float(np.sum(prad * A)) * L
                Pion_v = float(np.sum(pion * A)) * L
                W0 = max((W0 + (Pohm_v - Prad_v - Pion_v) * dt) / (1 + dt / tau), 0.0)
                Te0 = W0 / (cW * n_new)
                T = P.Te_edge + (max(Te0, P.Te_edge) - P.Te_edge) * shapeT if Te0 > P.Te_edge else Te0 * np.ones(N)
            n_vol = n_new
            Pohm_tot = float(np.sum(pohm * A)) * L
            Prad_tot = float(np.sum(prad * A)) * L
            t_left -= dt
            if T[0] < P.Te_dead:
                break
        self.T, self.I, self.n_vol, self.n0, self.Q = T, I, n_vol, n0, Q
        if imp_wall or lz_tab:
            self.nZw = nZw
            self.f_Z = P.f_imp + nZw / n_vol
            if lz_tab:
                zb = lz_mix(T, ne_tau, P.imp_share_O)[1]
                self.zeff_r = (1 + self.f_Z * zb * zb) / (1 + self.f_Z * zb)
                self.zeff = float(np.sum(self.zeff_r * A)) / self.A_tot
            else:
                self.zeff = (1 + self.f_Z * Z2) / (1 + self.f_Z * Z)
        self._derived(Ith)
        if W0 is not None:
            self.W = W0
        self.Prad = Prad_tot
        self.Bt = Bt_ = max(Bt, 1e-3)
        self.q0 = float(2 * math.pi * self.rf[0]**2 * Bt_ / (MU0 * m.R0 * max(I[0], 1e-6))) if I[0] > 0 else float("inf")

    def _diffuse_current(self, I, eta, Ith, dt):
        """Backward-Euler step of dI/dt = (2 pi r / mu0) dE/dr, E = eta dI/dA; unknowns I[0..N-2], I[N-1] = Ith."""
        A, g_f, N = self.A, self.g_f, self.N
        ea = eta / A
        lo = -dt * g_f * ea[:-1]
        up = -dt * g_f * ea[1:]
        di = 1.0 - lo - up
        rhs = I[:-1].copy()
        rhs[-1] += dt * g_f[-1] * ea[-1] * Ith
        out = np.empty(N)
        out[:-1] = tridiag(lo, di, up, rhs)
        out[-1] = Ith
        return out

    def _chi0_running(self, tau):
        """chi_norm 1: chi0 such that the steady state of conduction with the present ohmic heating profile holds the
        stored energy W = tau_E (Pohm - Prad), edge part included, as the 0D core (and the start-up) does: steady
        div(c chi0 s(r) grad T) = -S gives W_exc = tau1 P / chi0, tau1 from one tridiagonal solve with chi0 = 1, so
        chi0 = tau1 / (tau - W_edge / P_net). Without it chi0 is set from the slowest decay mode (chi_norm 0), and with
        central heating the profiles then hold ~1.4x the 0D core's W/P (README 2026-12-01/02, Agent B)."""
        P, A, N, dr, a, rf, L = self.P, self.A, self.N, self.dr, self.m.a, self.rf, self.L_tor
        S = self.eta * self.j ** 2
        Ptot = float(np.sum(S * A)) * L
        if Ptot <= 0 or not np.all(np.isfinite(S)):
            return 1.0 / (self.mu_cond * tau)
        c = self._c(self.n_vol)
        chi_f = 1 + P.chi_shape * (rf / a) ** 2
        K = 0.5 * (c[:-1] + c[1:]) * chi_f[:-1] * 2 * math.pi * rf[:-1] / dr
        Ka = c[-1] * chi_f[-1] * 2 * math.pi * a / (0.5 * dr)
        lo = np.zeros(N); up = np.zeros(N)
        lo[1:] = -K / A[1:]
        up[:-1] = -K / A[:-1]
        di = -lo - up
        di[-1] += Ka / A[-1]
        Tx = tridiag(lo, di, up, S)                                       # excess over T(a), chi0 = 1
        tau1 = float(np.sum(c * Tx * A)) * L / Ptot
        W_edge = float(np.sum(c * A)) * L * P.Te_edge
        P_net = max(self.Pohm - self.Prad, 0.1 * self.Pohm, 1e-3)
        return tau1 / max(tau - W_edge / P_net, P.chi_norm_floor * tau)

    def _conduct(self, T, c, c_new, chi_f, gain, loss, dt, T_edge):
        """One step of c_new T' = c T + dt [div(c chi grad T') + gain - loss T'], T'(a) = T_edge (half a cell out)."""
        A, N, dr, a, rf = self.A, self.N, self.dr, self.m.a, self.rf
        cf = 0.5 * (c_new[:-1] + c_new[1:])                               # c at internal faces
        K = cf * chi_f[:-1] * 2 * math.pi * rf[:-1] / dr                    # W per eV per m (internal faces)
        Ka = c_new[-1] * chi_f[-1] * 2 * math.pi * a / (0.5 * dr)            # edge face
        lo = np.zeros(N); up = np.zeros(N)
        lo[1:] = -dt * K / A[1:]
        up[:-1] = -dt * K / A[:-1]
        di = c_new - lo - up + dt * loss
        di[-1] += dt * Ka / A[-1]
        rhs = c * T + dt * gain
        rhs[-1] += dt * Ka / A[-1] * T_edge
        return np.maximum(tridiag(lo, di, up, rhs), 0.1)

    def profiles(self):
        """Snapshot for plots: r [m], T [eV], j [A/m^2], q, n_e [m^-3]."""
        q = 2 * math.pi * self.rf**2 * getattr(self, "Bt", 0.0) / (MU0 * self.m.R0 * np.maximum(self.I, 1e-6))
        return {"r": self.rc.copy(), "T": self.T.copy(), "j": self.j.copy(), "q": q, "ne": self.n_vol * self.gn}
