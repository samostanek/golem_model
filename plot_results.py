"""Figures: validation against measured shots, and nominal traces of the proposal lines.

    python plot_results.py validate     -> results/validation.png
    python plot_results.py pid          -> results/pid_validation.png   (closed-loop PID shots 54969-54984)
    python plot_results.py proposal     -> results/proposal_traces.png  (needs run_proposal.py first)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from calibrate import scenario_of
from gm.circuit import toroidal_field
from gm.params import default_params
from gm.shots import load
from gm.simulate import run

OUT = Path(__file__).with_name("results")
VALIDATION = (55094, 55118, 54785, 55039, 55075, 55074, 55064, 55099)


def validate():
    P = default_params()
    fig, ax = plt.subplots(len(VALIDATION), 2, figsize=(13, 2.3 * len(VALIDATION)), sharex=True)
    for row, n in zip(ax, VALIDATION):
        s = load(n)
        res = run(scenario_of(s, record_ms=75), P, h=25e-6)
        tp, ip = s.signal("Ip")
        tu, u = s.signal("U_loop")
        row[0].plot(tp * 1e3, ip / 1e3, "k", lw=0.8, label=f"#{n} measured")
        row[0].plot(res.t * 1e3, res.traces["Ip"] / 1e3, "C1", lw=1.2,
                    label=f"model: {res.duration_ms:.0f} ms, {res.end_reason[:28]}")
        row[0].set_ylabel("Ip [kA]")
        row[0].set_ylim(-0.5, 17)
        row[0].legend(fontsize=7, loc="upper right")
        row[0].set_title(f"#{n}: {s.U_bt:.0f}/{s.U_cd:.0f} V, {s.pressure_mpa:g} mPa, measured {s.duration_ms:.1f} ms",
                         fontsize=8)
        row[1].plot(tu * 1e3, u, "k", lw=0.5)
        row[1].plot(res.t * 1e3, res.traces["U_loop"], "C1", lw=1)
        row[1].set_ylim(-1, 14)
        row[1].set_ylabel("U_loop [V]")
    for a in ax[-1]:
        a.set_xlabel("t [ms]")
    fig.tight_layout()
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "validation.png", dpi=80)


PID_SHOTS = (54969, 54972, 54975, 54976, 54978, 54981, 54983, 54984)


def pid():
    """Closed-loop PID shots with the AE Techron scope: DAC A, AE Techron current and Ip, model vs measured."""
    from calibrate import scope_record
    P = default_params()
    fig, ax = plt.subplots(len(PID_SHOTS), 2, figsize=(13, 2.2 * len(PID_SHOTS)), sharex=True)
    for row, n in zip(ax, PID_SHOTS):
        s = load(n)
        res = run(scenario_of(s, record_ms=50), P, h=25e-6)
        t, v, I = scope_record(n)
        tp, ip = s.signal("Ip")
        row[0].plot(t * 1e3, v, "k", lw=0.6, label=f"#{n} DAC A measured")
        row[0].plot(res.t * 1e3, res.traces["dac"], "C1", lw=1, label="model")
        row[0].set_ylim(-2.5, 2.5)
        row[0].set_ylabel("DAC A [V]")
        row[0].legend(fontsize=7)
        row[1].plot(tp * 1e3, ip / 1e3, "k", lw=0.6, label="Ip measured [kA]")
        row[1].plot(res.t * 1e3, res.traces["Ip"] / 1e3, "C1", lw=1, label=f"Ip model ({res.duration_ms:.0f} ms)")
        row[1].plot(t * 1e3, I / 20, "C2", lw=0.5, label="AE Techron measured / 20 [A]")
        row[1].plot(res.t * 1e3, res.traces["Ia"] / 20, "C3", lw=0.8, label="AE Techron model / 20 [A]")
        row[1].legend(fontsize=6)
        row[1].set_xlim(0, 40)
    for a in ax[-1]:
        a.set_xlabel("t [ms]")
    fig.tight_layout()
    fig.savefig(OUT / "pid_validation.png", dpi=75)


def proposal(names=None, tag=""):
    names = names or ["REF-55094", "REF-noCS", "P0", "P3 SP60", "P5 SPq35", "P5d SPq35+POSx", "W1 REF-55094+POSx"]
    fig, ax = plt.subplots(6, 1, figsize=(11, 15), sharex=True)
    P = default_params()
    for k, name in enumerate(names):
        f = OUT / f"trace{tag}_{name.replace(' ', '_').replace('/', '-').replace('=', '')}.npz"
        if not f.exists():
            continue
        d = np.load(f)
        t = d["t"] * 1e3
        c = f"C{k}"
        ax[0].plot(t, d["Ip"] / 1e3, c, lw=1, label=name)
        ax[1].plot(t, d["U_loop"], c, lw=0.8)
        ax[2].plot(t, d["phi"], c, lw=0.8)
        ax[3].plot(t, d["q"], c, lw=0.8)
        ax[4].plot(t, d["Ia"], c, lw=0.8)
        ax[5].plot(t, d["shift"], c, lw=0.8)
    for a, lab in zip(ax, ["Ip [kA]", "U_loop [V]", "core flux [V s]", "q(a)", "AE Techron I_aux [A]", "shift / a"]):
        a.set_ylabel(lab)
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=8)
    ax[1].set_ylim(-1, 10)
    ax[3].set_ylim(0, 10)
    ax[-1].set_xlabel("t [ms]")
    fig.tight_layout()
    fig.savefig(OUT / f"proposal_traces{tag}.png", dpi=80)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "validate"
    {"validate": validate, "proposal": proposal, "pid": pid}[what]()
