"""Toroidal-field bank and the current-drive transformer circuit.

The transformer is lumped into one core flux per turn, phi [V s]. Every winding
links it: the primary (N1 turns, fed by the Ecd bank), the auxiliary winding
(N_aux turns, fed by the AE Techron), the chamber (1 turn) and the plasma
(1 turn). The loop voltage is d(phi)/dt. The net ampere-turns F = N1 I1 +
N_aux I_aux - I_p - I_ch magnetize the core, with d(phi)/dF = Lam(phi), which
falls steeply once the core saturates: Lam = Lam0 / (1 + (|phi|/phi_s)^phi_k) + Lam_air. This one curve is what ends the long shots
(KB physics/safety-factor-mhd-disruptions.md §7: flux exhausted at 0.17-0.20 V s).

Each step is backward Euler on the linear part, with Lam frozen over the step.
"""
import math

import numpy as np


def toroidal_field(t, U_bt, t_bt, m):
    """Bt at R0 [T] for an array of times [s]. RLC from t_bt, crowbar at U_C = 0."""
    t = np.asarray(t, dtype=float)
    tau = np.clip(t - t_bt, 0.0, None)
    L, R, C = m.L_bt, m.R_bt, m.C_bt
    a = R / (2 * L)
    w = math.sqrt(max(1 / (L * C) - a * a, 1e-9))
    I = U_bt / (w * L) * np.exp(-a * tau) * np.sin(w * tau)
    t_crow = math.atan2(w, -a) / w          # capacitor voltage reaches 0 here (current peak)
    I_crow = U_bt / (w * L) * math.exp(-a * t_crow) * math.sin(w * t_crow)
    late = tau > t_crow
    I = np.where(late, I_crow * np.exp(-(tau - t_crow) * R / L), I)
    return m.k_bt * 1e-3 * I


class Transformer:
    """State of the Ecd bank, primary, core, chamber, plasma loop and auxiliary winding."""

    def __init__(self, m, U_cd):
        self.m = m
        self.Uc = float(U_cd)
        self.I1 = 0.0
        self.Ich = 0.0
        self.Ip = 0.0
        self.Ia = 0.0
        self.phi = m.phi0
        self.F = 0.0                 # net magnetizing ampere-turns
        self.primary_on = False
        self.primary_spent = False   # thyristor has turned off
        self.clamped = False         # crowbar conducting
        self.U_loop = 0.0
        self.V_aux = 0.0
        self.Lp_prev = None          # plasma inductance of the previous step (None: no plasma circuit yet)

    def lam(self, phi):
        m = self.m
        x = abs(phi) / m.phi_s
        return m.Lam0 / (1.0 + x ** m.phi_k) + m.Lam_air

    def fire(self):
        if not self.primary_spent:
            self.primary_on = True

    def _solve(self, h, plasma, Rp, Lp, Ip_set, aux_mode, aux_value):
        """One backward-Euler step: the 6x6 linear system of _solve_dense, solved by elimination. Every current is
        linear in the new core flux phi (x = a + c*phi); the core equation then gives phi. Same result to
        rounding, ~10x faster than numpy's solve for a 6x6 system."""
        m = self.m
        lam = self.lam(self.phi)
        phi0 = self.phi
        # primary current I1 = a1 + c1*phi and bank voltage
        if self.primary_on:
            b1 = m.L_sigma / h * self.I1 + m.N1 / h * phi0
            if self.clamped:
                d = m.R1 + m.L_sigma / h
                a1 = b1 / d
            else:
                d = h / m.C_cd + m.R1 + m.L_sigma / h
                a1 = (b1 + self.Uc) / d
            c1 = -m.N1 / h / d
        else:
            a1 = c1 = 0.0
        # chamber
        dch = m.R_ch + m.L_ch / h
        ach = (m.L_ch / h * self.Ich - phi0 / h) / dch
        cch = 1.0 / h / dch
        # plasma
        if plasma == "circuit":
            Lp_old = self.Lp_prev if self.Lp_prev is not None else Lp       # d(Lp Ip)/dt: Lp may change in time
            dp = Rp + Lp / h
            ap = (Lp_old / h * self.Ip - phi0 / h) / dp
            cp = 1.0 / h / dp
        else:
            ap = Ip_set if plasma == "prescribed" else 0.0
            cp = 0.0
        # auxiliary winding
        if aux_mode == "current":
            k = h / m.amp_tau
            aa = (self.Ia + k * aux_value) / (1 + k)
            ca = 0.0
        else:  # voltage
            da = m.R_aux + m.L_aux_sigma / h
            aa = (aux_value + m.L_aux_sigma / h * self.Ia + m.N_aux / h * phi0) / da
            ca = -m.N_aux / h / da
        # core: N1 I1 + N_aux IA - IP - ICH - phi/lam = F_old - phi_old/lam
        rhs = self.F - phi0 / lam - (m.N1 * a1 + m.N_aux * aa - ap - ach)
        coef = m.N1 * c1 + m.N_aux * ca - cp - cch - 1.0 / lam
        phi = rhs / coef
        I1 = a1 + c1 * phi
        if not self.primary_on:
            UC = self.Uc
        elif self.clamped:
            UC = 0.0
        else:
            UC = self.Uc - h / m.C_cd * I1
        return UC, I1, ach + cch * phi, ap + cp * phi, phi, aa + ca * phi

    def _solve_dense(self, h, plasma, Rp, Lp, Ip_set, aux_mode, aux_value):
        """Reference: the same backward-Euler step as one 6x6 linear solve (used by test_model.py)."""
        m = self.m
        lam = self.lam(self.phi)
        A = np.zeros((6, 6))
        b = np.zeros(6)
        UC, I1, ICH, IP, PHI, IA = range(6)
        # bank
        if self.primary_on and not self.clamped:
            A[0, UC] = 1; A[0, I1] = h / m.C_cd; b[0] = self.Uc
        elif self.clamped:
            A[0, UC] = 1; b[0] = 0.0
        else:
            A[0, UC] = 1; b[0] = self.Uc
        # primary loop
        if self.primary_on:
            A[1, UC] = -1; A[1, I1] = m.R1 + m.L_sigma / h; A[1, PHI] = m.N1 / h
            b[1] = m.L_sigma / h * self.I1 + m.N1 / h * self.phi
        else:
            A[1, I1] = 1; b[1] = 0.0
        # chamber
        A[2, ICH] = m.R_ch + m.L_ch / h; A[2, PHI] = -1 / h
        b[2] = m.L_ch / h * self.Ich - self.phi / h
        # plasma
        if plasma == "circuit":
            Lp_old = self.Lp_prev if self.Lp_prev is not None else Lp       # d(Lp Ip)/dt: Lp may change in time
            A[3, IP] = Rp + Lp / h; A[3, PHI] = -1 / h
            b[3] = Lp_old / h * self.Ip - self.phi / h
        else:
            A[3, IP] = 1; b[3] = Ip_set if plasma == "prescribed" else 0.0
        # core
        A[4, I1] = m.N1; A[4, IA] = m.N_aux; A[4, IP] = -1; A[4, ICH] = -1; A[4, PHI] = -1 / lam
        b[4] = self.F - self.phi / lam
        # auxiliary winding
        if aux_mode == "current":
            k = h / m.amp_tau
            A[5, IA] = 1; b[5] = (self.Ia + k * aux_value) / (1 + k)
        else:  # voltage
            A[5, IA] = m.R_aux + m.L_aux_sigma / h; A[5, PHI] = m.N_aux / h
            b[5] = aux_value + m.L_aux_sigma / h * self.Ia + m.N_aux / h * self.phi
        return np.linalg.solve(A, b)

    def step(self, h, plasma="none", Rp=0.0, Lp=1e-6, Ip_set=0.0, I_aux_cmd=0.0, aux_active=False):
        """Advance by h. plasma: 'none', 'circuit' (Rp, Lp given) or 'prescribed' (Ip_set).
        aux_active: the AE Techron is powered and drives the auxiliary winding as a current
        source; when the induced N_aux * U_loop exceeds its compliance it holds +-amp_v_max
        and its current is limited to +-amp_i_max. Unpowered, the winding is open (Ia = 0)."""
        m = self.m
        I_cmd = max(-m.amp_i_max, min(m.amp_i_max, I_aux_cmd)) if aux_active else 0.0
        mode, value = "current", I_cmd
        for _ in range(4):
            x = self._solve(h, plasma, Rp, Lp, Ip_set, mode, value)
            Uc, I1, Ich, Ip, phi, Ia = x
            if self.primary_on and m.thyristor and I1 < 0:
                self.primary_on = False; self.primary_spent = True
                continue
            if self.primary_on and m.crowbar and not self.clamped and Uc < 0:
                self.clamped = True
                continue
            V_aux = (m.R_aux + m.L_aux_sigma / h) * Ia - m.L_aux_sigma / h * self.Ia + m.N_aux * (phi - self.phi) / h
            if aux_active and mode == "current" and abs(V_aux) > m.amp_v_max:
                mode, value = "voltage", math.copysign(m.amp_v_max, V_aux)
                continue
            if mode == "voltage" and abs(Ia) > m.amp_i_max:
                mode, value = "current", math.copysign(m.amp_i_max, Ia)
                x = self._solve(h, plasma, Rp, Lp, Ip_set, mode, value)
                Uc, I1, Ich, Ip, phi, Ia = x
                V_aux = math.copysign(m.amp_v_max, V_aux)
            break
        self.U_loop = (phi - self.phi) / h
        self.Uc, self.I1, self.Ich, self.Ip, self.phi, self.Ia = Uc, I1, Ich, Ip, phi, Ia
        self.V_aux = V_aux if mode == "current" else value
        self.F = m.N1 * I1 + m.N_aux * Ia - Ip - Ich
        self.Lp_prev = Lp if plasma == "circuit" else None
        return self.U_loop
