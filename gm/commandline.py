"""Read a legacy `./Dirigent.sh --discharge ...` line into a Scenario (nothing is executed).

Understood groups (as in conductor/operation/discharge/legacy/command_line.py):
  --infrastructure.bt_ecd "U_Bt=775,t_Bt=1000,U_cd=320,t_cd=1200,O_Bt='CW',O_cd='CW'"
  --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0"
  --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='...',..."
  --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='...',PID_Kp=..,PID_Ki=..,
                                         PID_Kd=..,waveform_FF='...',FPGA_bitstream_version='1.2.0'"
Bank voltages are the REQUESTED ones; Scenario.bank_reach (0.96) converts to what the banks reach.
Unknown groups (diagnostics, preionization, ...) are ignored; parse_verbose lists them. --comment becomes Scenario.name.
to_line is the inverse: the command line of a Scenario (what Conductor's legacy CLI takes).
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


KNOWN = {   # group -> keys the model reads; others are listed by parse_verbose
    "infrastructure.bt_ecd": {"U_Bt", "U_cd", "t_Bt", "t_cd"},
    "infrastructure.workinggas": {"p_H"},
    "infrastructure.positionstabilization": {"main_switch", "radial_switch", "radial_waveform", "vertical_switch",
                                             "vertical_waveform"},
    "infrastructure.currentstabilization": {"main_switch", "waveform", "FPGA_waveform", "waveform_FF", "PID_Kp",
                                            "PID_Ki", "PID_Kd", "FPGA_bitstream_version"},
}
DEFAULTS_UNUSED = {"O_Bt": "CW", "O_cd": "CW", "S_mode": "p_wg", "S_gas": "H", "U_v": "0"}   # not modelled, silent when so


def _number(group, key, value, cast=float):
    try:
        return cast(float(value))
    except (TypeError, ValueError):
        raise ValueError(f"--{group}: {key}={value!r} is not a number") from None


def _check_waveform(group, key, text, time_unit):
    """'t,value;...' with numeric pairs; time_unit only for the message."""
    for part in text.replace(" ", "").split(";"):
        if not part:
            continue
        bits = part.split(",")
        try:
            if len(bits) != 2:
                raise ValueError
            float(bits[0]), float(bits[1])
        except ValueError:
            raise ValueError(f"--{group}: {key} has a bad point {part!r} (expected '{time_unit},value;...')") from None


def parse_verbose(line, **pid_extra):
    """(Scenario, notes): the Scenario of a command line, and a note for each part of it the model does not use.
    Raises ValueError (with the group and key) on a line it cannot read."""
    line = line.replace("\\\n", " ")
    try:
        tokens = shlex.split(line)
    except ValueError as e:
        raise ValueError(f"cannot split the command line: {e}") from None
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
        else:
            raise ValueError(f"unexpected token {tok!r} (values follow a --group)")
    notes = []
    for gname in groups:
        if gname not in KNOWN and gname not in ("discharge", "comment"):
            notes.append(f"--{gname}: not modelled, ignored")
    sc = Scenario()
    if "infrastructure.bt_ecd" not in groups:
        notes.append(f"no --infrastructure.bt_ecd: defaults U_Bt={sc.U_bt:g}, t_Bt={sc.t_bt_us:g}, "
                     f"U_cd={sc.U_cd:g}, t_cd={sc.t_cd_us:g}")
    parsed = {}
    for gname, keys in KNOWN.items():
        g = _assignments(groups.get(gname, ""))
        parsed[gname] = g
        extra = [f"{k}={v!r}" for k, v in g.items() if k not in keys and DEFAULTS_UNUSED.get(k) != v]
        if extra:
            notes.append(f"--{gname}: not modelled: " + ", ".join(extra))
    g = parsed["infrastructure.bt_ecd"]
    grp = "infrastructure.bt_ecd"
    sc.U_bt = _number(grp, "U_Bt", g.get("U_Bt", sc.U_bt))
    sc.U_cd = _number(grp, "U_cd", g.get("U_cd", sc.U_cd))
    sc.t_bt_us = _number(grp, "t_Bt", g.get("t_Bt", sc.t_bt_us))
    sc.t_cd_us = _number(grp, "t_cd", g.get("t_cd", sc.t_cd_us))
    g = parsed["infrastructure.workinggas"]
    if "p_H" in g:
        sc.pressure_mpa = _number("infrastructure.workinggas", "p_H", g["p_H"])
    elif "infrastructure.workinggas" in groups:
        notes.append(f"--infrastructure.workinggas: no p_H, default {sc.pressure_mpa:g} mPa")
    grp = "infrastructure.positionstabilization"
    g = parsed[grp]
    if g.get("main_switch") == "on":
        if g.get("radial_switch", "on") == "on":
            sc.radial_waveform = g.get("radial_waveform", "")
            _check_waveform(grp, "radial_waveform", sc.radial_waveform, "t_us")
        if g.get("vertical_switch", "on") == "on":
            sc.vertical_waveform = g.get("vertical_waveform", "")
            _check_waveform(grp, "vertical_waveform", sc.vertical_waveform, "t_us")
    grp = "infrastructure.currentstabilization"
    g = parsed[grp]
    if g.get("main_switch") == "on" and g.get("waveform"):
        sc.cs_waveform = g["waveform"]
        _check_waveform(grp, "waveform", sc.cs_waveform, "t_us")
    if g.get("FPGA_waveform"):
        version = g.get("FPGA_bitstream_version", "1.1.1")
        _check_waveform(grp, "FPGA_waveform", g["FPGA_waveform"], "t_ms")
        _check_waveform(grp, "waveform_FF", g.get("waveform_FF", ""), "t_ms")
        extra = {"k1_fixed": k1_fixed_in(version), **pid_extra}
        sc.pid = PidConfig(setpoint=g["FPGA_waveform"], feed_forward=g.get("waveform_FF", ""),
                           Kp=_number(grp, "PID_Kp", g.get("PID_Kp", 0), int),
                           Ki=_number(grp, "PID_Ki", g.get("PID_Ki", 0), int),
                           Kd=_number(grp, "PID_Kd", g.get("PID_Kd", 0), int),
                           window_s=window_for(version),
                           output_integrator=has_output_integrator(version),
                           **extra)
        p = sc.pid
        what = "feed-forward only" if p.Kp == p.Ki == p.Kd == 0 else f"Kp={p.Kp}, Ki={p.Ki}, Kd={p.Kd}"
        notes.append(f"real_time_pid on (FPGA_waveform given{', main_switch off' if g.get('main_switch') != 'on' else ''}): "
                     f"bitstream {version}, window {p.window_s * 1e3:g} ms, "
                     f"{'output integrator' if p.output_integrator else 'no output integrator'}"
                     f"{', K1 fixed' if p.k1_fixed else ''}; {what}")
    sc.name = groups.get("comment", "")
    return sc, notes


def parse(line, **pid_extra):
    return parse_verbose(line, **pid_extra)[0]


def bitstream_of(pid):
    """The bitstream version a PidConfig corresponds to (window, output integrator, K1)."""
    if pid.window_s >= 0.130:
        return "1.3.0"
    if pid.window_s >= 0.075:
        return "1.2.0"
    return "1.1.1" if pid.output_integrator else "1.0.0"


def to_line(sc, comment=None):
    """The legacy (Conductor) command line of Scenario sc: parse(to_line(sc)) gives sc back (record_ms and
    bank_reach are not on the line). Voltages are written as they are in sc, i.e. as requested."""
    def num(x):
        return f"{x:.10g}"
    parts = ["./Dirigent.sh", "--discharge",
             "--infrastructure.bt_ecd",
             f"\"U_Bt={num(sc.U_bt)},t_Bt={num(sc.t_bt_us)},U_cd={num(sc.U_cd)},t_cd={num(sc.t_cd_us)},O_Bt='CW',O_cd='CW'\"",
             "--infrastructure.workinggas", f"\"S_mode='p_wg',S_gas='H',p_H={num(sc.pressure_mpa)},U_v=0\""]
    if sc.radial_waveform or sc.vertical_waveform:
        pos = ["main_switch='on'"]
        pos.append(f"radial_switch='on',radial_waveform='{sc.radial_waveform}'" if sc.radial_waveform else "radial_switch='off'")
        pos.append(f"vertical_switch='on',vertical_waveform='{sc.vertical_waveform}'" if sc.vertical_waveform
                   else "vertical_switch='off'")
        parts += ["--infrastructure.positionstabilization", '"' + ",".join(pos) + '"']
    if sc.cs_waveform or sc.pid:
        cs = [f"main_switch='on',waveform='{sc.cs_waveform}'" if sc.cs_waveform else "main_switch='off'"]
        if sc.pid:
            p = sc.pid
            cs.append(f"FPGA_waveform='{p.setpoint}'")
            if p.feed_forward:
                cs.append(f"waveform_FF='{p.feed_forward}'")
            cs.append(f"PID_Kp={p.Kp},PID_Ki={p.Ki},PID_Kd={p.Kd},FPGA_bitstream_version='{bitstream_of(p)}'")
        parts += ["--infrastructure.currentstabilization", '"' + ",".join(cs) + '"']
    text = sc.name if comment is None else comment
    if text:
        parts += ["--comment", shlex.quote(text) if "'" not in text else '"' + text.replace('"', "'") + '"']
    return " ".join(parts)
