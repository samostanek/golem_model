"""Position waveforms that follow what the model says the column needs.

From a run without position effects: required B_v(t) minus the core's share
kappa * (unsaturated fraction) gives the radial-coil field; the stray radial field
(br_stray_rel x the core deficit) gives the vertical one. Divided by the coil gains
and rounded to breakpoints every 5 ms, clipped to +-v_max, starting and ending at 0 V.
The amplitude rests on the crude position calibration: treat the result as a
starting shape for an amplitude scan, not as a setting.
"""
import math

import numpy as np

from .params import MU0


def suggest(res, P, v_max=16.0, step_ms=5.0, t_first_ms=4.0, end_ms=None):
    m, pl = P.machine, P.plasma
    t, Ip, phi = res.t, np.abs(res.traces["Ip"]), res.traces["phi"]
    lam = m.Lam0 / (1.0 + (np.abs(phi) / m.phi_s) ** m.phi_k) + m.Lam_air
    core = np.clip((lam - m.Lam_air) / m.Lam0, 0, 1)
    Bv = MU0 * Ip / (4 * math.pi * m.R0) * (math.log(8 * m.R0 / m.a) + 0.1 + pl.li / 2 - 1.5)
    radial = Bv * (1 - pl.kappa_iron * core) / (pl.g_radial_mT * 1e-3)
    vertical = -pl.br_stray_rel * (1 - core) * Bv / (pl.g_vertical_mT * 1e-3)
    end = end_ms or (res.t_end * 1e3 if res.t_end else t[-1] * 1e3)
    knots = np.arange(t_first_ms, end + step_ms, step_ms)

    def wave(y):
        vals = np.clip(np.interp(knots * 1e-3, t, y), -v_max, v_max)
        pts = [(1000, 0)] + [(int(k * 1000), int(round(v))) for k, v in zip(knots, vals)]
        pts.append((int((end + 10) * 1000), 0))
        return ";".join(f"{a},{b}" for a, b in pts)

    return wave(radial), wave(vertical)
