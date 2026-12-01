"""Read a legacy `./Dirigent.sh --discharge ...` line into a Scenario (nothing is executed).

Understood groups (as in conductor/operation/discharge/legacy/command_line.py):
  --infrastructure.bt_ecd "U_Bt=775,t_Bt=1000,U_cd=320,t_cd=1200,O_Bt='CW',O_cd='CW'"
  --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0"
  --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='...',..."
  --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='...',PID_Kp=..,PID_Ki=..,
                                         PID_Kd=..,waveform_FF='...',FPGA_bitstream_version='1.2.0'"
Bank voltages are the REQUESTED ones; Scenario.bank_reach (0.96) converts to what the banks reach.
Unknown groups (diagnostics, preionization, --comment) are ignored.
"""
import re
import shlex

from .fpga import PidConfig
from .simulate import Scenario


def _assignments(text):
    out = {}
    for m in re.finditer(r"(\w+)=('([^']*)'|[^,]*)", text):
        key, raw, quoted = m.group(1), m.group(2), m.group(3)
        out[key] = quoted if quoted is not None else raw
    return out


def has_output_integrator(version):
    try:
        return tuple(int(x) for x in str(version).split(".")) >= (1, 1, 0)
    except ValueError:
        return True


def _version(version):
    try:
        return tuple(int(x) for x in str(version).split("."))
    except ValueError:
        return None


def window_for(version):
    """Shot window of the bitstream: 130 ms from 1.3.0, 75 ms from 1.2.0, 50 ms before."""
    parts = _version(version)
    if parts is None:
        return 0.050
    return 0.130 if parts >= (1, 3, 0) else 0.075 if parts >= (1, 2, 0) else 0.050


def k1_fixed_in(version):
    """K1 (DAC clamp polarity) is fixed from 1.3.0: control + feed-forward saturates."""
    parts = _version(version)
    return parts is not None and parts >= (1, 3, 0)


def parse(line, **pid_extra):
    tokens = shlex.split(line)
    if tokens and tokens[0].endswith("Dirigent.sh"):
        tokens = tokens[1:]
    groups, name = {}, None
    for tok in tokens:
        if tok.startswith("--"):
            name = tok[2:]
            groups.setdefault(name, "")
        elif name:
            groups[name] = tok
            name = None
    sc = Scenario()
    g = _assignments(groups.get("infrastructure.bt_ecd", ""))
    sc.U_bt = float(g.get("U_Bt", sc.U_bt))
    sc.U_cd = float(g.get("U_cd", sc.U_cd))
    sc.t_bt_us = float(g.get("t_Bt", sc.t_bt_us))
    sc.t_cd_us = float(g.get("t_cd", sc.t_cd_us))
    g = _assignments(groups.get("infrastructure.workinggas", ""))
    if "p_H" in g:
        sc.pressure_mpa = float(g["p_H"])
    g = _assignments(groups.get("infrastructure.positionstabilization", ""))
    if g.get("main_switch") == "on":
        if g.get("radial_switch", "on") == "on":
            sc.radial_waveform = g.get("radial_waveform", "")
        if g.get("vertical_switch", "on") == "on":
            sc.vertical_waveform = g.get("vertical_waveform", "")
    g = _assignments(groups.get("infrastructure.currentstabilization", ""))
    if g.get("main_switch") == "on" and g.get("waveform"):
        sc.cs_waveform = g["waveform"]
    if g.get("FPGA_waveform"):
        version = g.get("FPGA_bitstream_version", "1.1.1")
        extra = {"k1_fixed": k1_fixed_in(version), **pid_extra}
        sc.pid = PidConfig(setpoint=g["FPGA_waveform"], feed_forward=g.get("waveform_FF", ""),
                           Kp=int(float(g.get("PID_Kp", 0))), Ki=int(float(g.get("PID_Ki", 0))),
                           Kd=int(float(g.get("PID_Kd", 0))),
                           window_s=window_for(version),
                           output_integrator=has_output_integrator(version),
                           **extra)
    return sc
