"""Behavioural model of the SignalLab 250-12 current-stabilization bitstream.

Follows docs/architecture.md of the FPGA project (dirigent repo,
Devices/ITs/SignalLab-a/CurrentStabilization/GOLEM_SignalLab250-12_current_stab),
evaluated once per simulation step h instead of every 8 ns clock: the inputs
are held over the step and every per-cycle accumulation is summed over its
h * 125 MHz cycles (the I term's ramp within the step included). Checked against
the 1.3.0 RTL under Verilator on 36 canned cases (test_model.py).
Kept from the RTL, because they can matter in a shot:
  K1  control + feed-forward outside 14 bits sends DAC A to the OPPOSITE full scale
  K2  the error Ip - setpoint wraps at 14 bits instead of saturating
  K19 DAC A steps to 0 and every integrator clears when the window closes
  the output integrator (954 s^-1 at Kp = 4096) after the PID, so Kp acts as
  an integral gain and Ki as a double integral.
"""
from dataclasses import dataclass, field
from bisect import bisect_left
import math

F_CLK = 125e6
# Rogowski counts -> amperes, measured 2026-11-30 (calibrate-free check in README): the recorded DAC A of the 15
# closed-loop shots 54969-54983 (bitstream 1.0.0, Ki 1-2), replayed through this model with the measured Ip + Ich,
# gives 1.340 A per count, sd 0.012 between shots, DAC A within 0.06 V rms (median). With Ip alone the fits scatter
# 0.90-1.18 and miss by 0.18 V. The DAC B monitor (SignalLab_I_p, 2.07 V at code 8192 from #54891's flat top)
# gives 1.38-1.42 against BasicDiagnostics Ip + Ich: 3-6 % higher, so +-0.05 A/count is the systematic.
AMPS_PER_COUNT = 1.34
AMPS_PER_COUNT_SD = 0.05


def wrap14(x):
    return ((int(x) + 8192) % 16384) - 8192


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def parse_pwl(text):
    """'t_ms,counts;...' -> list of (t [s], counts). First breakpoint must be at 0."""
    if not text:
        return [(0.0, 0.0)]
    pts = []
    for part in text.replace(" ", "").split(";"):
        if part:
            t, v = part.split(",")
            pts.append((float(t) * 1e-3, float(v)))
    return pts


def pwl_value(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0) if t1 > t0 else v1
    return pts[-1][1]


def _pwl_fast(ts, vs, t):
    """pwl_value on breakpoints split into times ts and values vs (same arithmetic, binary search)."""
    if t <= ts[0]:
        return vs[0]
    j = bisect_left(ts, t)
    if j == len(ts):
        return vs[-1]
    t0, t1 = ts[j - 1], ts[j]
    return vs[j - 1] + (vs[j] - vs[j - 1]) * (t - t0) / (t1 - t0) if t1 > t0 else vs[j]


def _sum_pid(p, i0, a, n):
    """Sum over n cycles of clamp(p + clamp(i0 + a k, 32 bit) / 2^18, 14 bit), k = 1..n, as the integral of
    that piecewise-linear function (exact between its kinks: where the accumulator or the output saturates)."""
    lo_i, hi_i, lo, hi = -2.0**31, 2.0**31 - 1, -8192.0, 8191.0
    if a == 0:                                   # no integral gain: constant over the step
        return clamp(p + clamp(i0, lo_i, hi_i) / 2**18, lo, hi) * n

    def f(k):
        return clamp(p + clamp(i0 + a * k, lo_i, hi_i) / 2**18, lo, hi)

    ks = {0.0, float(n)}
    if a != 0:
        for target in ((lo_i - i0) / a, (hi_i - i0) / a, ((lo - p) * 2**18 - i0) / a, ((hi - p) * 2**18 - i0) / a):
            if 0 < target < n:
                ks.add(target)
    ks = sorted(ks)
    return sum(0.5 * (f(k0) + f(k1)) * (k1 - k0) for k0, k1 in zip(ks, ks[1:]))


@dataclass
class PidConfig:
    setpoint: str = ""               # FPGA_waveform
    feed_forward: str = ""           # waveform_FF
    Kp: int = 0
    Ki: int = 0
    Kd: int = 0
    window_s: float = 0.050          # 0.050 up to bitstream 1.1.1, 0.075 in 1.2.0, 0.130 from 1.3.0
    amps_per_count: float = AMPS_PER_COUNT  # Rogowski counts -> A, measured (see AMPS_PER_COUNT)
    sees_chamber: bool = True        # the Rogowski reconstruction is Ip + chamber current, measured (see AMPS_PER_COUNT)
    offset_A: float = 0.0            # residual integration offset (54892 showed about -1.1 kA)
    dac_volts_full_scale: float = 2.2  # V at |code| = 8192 (54894: -2.15..-2.23 V at saturation)
    polarity: int = 1                # +1: positive DAC A gives positive AE Techron current (measured 54969-54984)
    output_integrator: bool = True   # in the path from bitstream 1.1.0; 1.0.0 sent the PID output to DAC A
    k1_fixed: bool = False           # bitstream 1.3.0 on: control + feed-forward saturates instead of jumping (K1)
    ki_scale: float = 1.0            # what-if, not a bitstream: a finer Ki step (Ki x 2^-k with k more fractional bits)


@dataclass
class Fpga:
    cfg: PidConfig
    sp: list = field(init=False)
    ff: list = field(init=False)
    i_acc: float = 0.0               # PID integrator (32-bit, /2^18)
    o_acc: float = 0.0               # output integrator (31-bit, /2^17)
    e_prev: int = 0
    dac_code_value: int = 0
    saturated: bool = False
    overflowed: bool = False

    def __post_init__(self):
        self.sp = parse_pwl(self.cfg.setpoint)
        self.ff = parse_pwl(self.cfg.feed_forward) if self.cfg.feed_forward else None
        self._sp = ([q[0] for q in self.sp], [q[1] for q in self.sp])
        self._ff = ([q[0] for q in self.ff], [q[1] for q in self.ff]) if self.ff else None

    def step(self, t, h, Ip_measured):
        """Returns the DAC A voltage at time t (t = 0 is the trigger)."""
        c = self.cfg
        if t < 0 or t >= c.window_s:
            self.i_acc = self.o_acc = 0.0; self.e_prev = 0; self.dac_code_value = 0
            return 0.0
        cycles = h * F_CLK
        ip_counts = clamp(math.floor((Ip_measured + c.offset_A) / c.amps_per_count), -8192, 8191)
        tm = t + 0.5 * h                                        # setpoint and FF ramp within the step: take its middle
        sp_counts = int(math.floor(_pwl_fast(*self._sp, tm)))     # the RTL's PWL keeps the integer part
        err = -wrap14(ip_counts - sp_counts)                    # setpoint - Ip, with the K2 wrap
        p = math.floor(err * c.Kp / 4096)
        i0 = self.i_acc
        a = err * c.Ki * c.ki_scale                             # I accumulator change per cycle
        self.i_acc = clamp(i0 + a * cycles, -2**31, 2**31 - 1)
        i = math.floor(self.i_acc / 2**18)
        d = math.floor(err * c.Kd / 1024) - math.floor(self.e_prev * c.Kd / 1024)
        self.e_prev = err
        # The error is held over the step. P is constant, I ramps by a per cycle, so the PID output
        # (P + I, saturated at 14 bits) is piecewise linear in the cycle count: its sum over the step
        # is integrated exactly (checked against the 1.3.0 RTL, test_model.py). D is non-zero only in
        # the cycle the error changes, so its contribution to the output integrator telescopes to d.
        out_a = clamp(p + i, -8192, 8191)
        if c.output_integrator:
            self.o_acc = clamp(self.o_acc + _sum_pid(p, i0, a, cycles) + d, -2**30, 2**30 - 1)
            control = clamp(math.floor(self.o_acc / 2**17), -8192, 8191)
        else:
            control = clamp(out_a + d, -8192, 8191)
        ff = int(math.floor(_pwl_fast(*self._ff, tm))) if self._ff else 0
        total = control + ff
        if c.k1_fixed:
            total = clamp(total, -8192, 8191)
        elif total > 8191:
            total = -8192; self.overflowed = True               # K1
        elif total < -8192:
            total = 8191; self.overflowed = True
        self.saturated = abs(control) >= 8191
        self.dac_code_value = total
        return c.polarity * total / 8192 * c.dac_volts_full_scale
