"""Figures and poloidal-plane animations for validate_day.py's output.

    python plot_day.py [--date 2026-11-30] [--shots 55134 55146 55170 55155] [--anim 55134 55146 55170]

Reads results/day_<date>/{0d,1d}.json and traces_{0d,1d}.npz, the cached shots (data/) and the interferometry
(data/ne/). Writes PNGs and MP4s (ffmpeg from imageio-ffmpeg, else GIF) into results/day_<date>/, and summary.json
with the common-window misfits (both models compared only while both the model and the record have a plasma).
"""
import argparse
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import animation
from matplotlib.colors import LinearSegmentedColormap

import calibrate as C
from gm.shots import load

HERE = Path(__file__).resolve().parent
A_MM = 85.0                       # limiter radius
VESSEL_MM = 100.0
INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e0", "#fcfcfb"
COL = {"meas": INK, "0d": "#2a78d6", "1d": "#eb6834"}
LABEL = {"meas": "measured", "0d": "0D model", "1d": "1D model"}
BLUE = LinearSegmentedColormap.from_list("blue_seq", ["#f4f8fd", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf",
                                                      "#184f95", "#0d366b"])
GROUP_SHORT = {"no probe": "no probe", "probe, stabilization on": "probe in, stabilization on",
               "probe, Techrons off": "probe in, amplifiers off"}

plt.rcParams.update({"font.family": "sans-serif", "font.size": 9.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
                     "legend.frameon": False, "axes.titlesize": 10, "axes.titleweight": "bold",
                     "axes.titlecolor": INK, "lines.linewidth": 1.6})


class Day:
    def __init__(self, date):
        self.dir = HERE / "results" / f"day_{date}"
        self.rows = {m: {r["shot"]: r for r in json.loads((self.dir / f"{m}.json").read_text())["rows"]}
                     for m in ("0d", "1d")}
        self.npz = {m: np.load(self.dir / f"traces_{m}.npz") for m in ("0d", "1d")}
        self.shots = sorted(self.rows["0d"])

    def tr(self, model, n, key):
        return self.npz[model][f"{n}/{key}"].astype(float)

    def has(self, model, n, key):
        return f"{n}/{key}" in self.npz[model].files


def meas(n):
    s = load(n)
    tp, ip = s.signal("Ip")
    tu, u = s.signal("U_loop")
    tn = np.arange(-1e-3, tp[-1], 1e-4)
    ne = C.measured_ne(n, tn)
    return s, (tp, ip), (tu, u), (tn, ne)


def model_end(d, m, n):
    t_end = d.rows[m][n].get("model_t_end_ms")
    return None if t_end is None else t_end * 1e-3


def ne_live(d, m, n):
    """The model's line-averaged n_e while it has a plasma (NaN before the start and after the end)."""
    t, v = d.tr(m, n, "t"), d.tr(m, n, "ne")
    te = model_end(d, m, n) or t[-1]
    return np.where((v > 0) & (t <= te), v, np.nan)


# ------------------------------------------------------------------------------------------------ summary numbers
def common_window(d):
    """Ip / U_loop / ne misfit while both the model and the record have a plasma: the shape of the discharge,
    without the cost of ending at a different time."""
    out = {}
    for n in d.shots:
        s, (tp, ip), (tu, u), (tn, ne) = meas(n)
        if not (s.t_start and s.t_end):
            continue
        out[n] = {}
        for m in ("0d", "1d"):
            t = d.tr(m, n, "t")
            te = model_end(d, m, n) or t[-1]
            k = (t >= C.plasma_start(s)) & (t <= min(te, s.t_end) - 1e-3)
            if k.sum() < 20:
                continue
            e_ip = d.tr(m, n, "Ip")[k] - np.interp(t[k], tp, ip)
            e_u = d.tr(m, n, "U_loop")[k] - np.interp(t[k], tu, u)
            row = {"ip_rms_kA": float(np.sqrt(np.mean(e_ip ** 2))) / 1e3, "ip_bias_kA": float(np.mean(e_ip)) / 1e3,
                   "u_rms_V": float(np.sqrt(np.mean(e_u ** 2))), "u_bias_V": float(np.mean(e_u))}
            if ne is not None:
                k2 = k & (t >= C.plasma_start(s) + 1e-3)
                e_n = d.tr(m, n, "ne")[k2] - np.interp(t[k2], tn, ne)
                row.update(ne_rms_1e18=float(np.sqrt(np.mean(e_n ** 2))) / 1e18, ne_bias_1e18=float(np.mean(e_n)) / 1e18)
            out[n][m] = row
    return out


def group_table(d, cw):
    groups = {}
    for n in d.shots:
        groups.setdefault(d.rows["0d"][n]["group"], []).append(n)
    fit = set(json.loads((HERE / "gm" / "fitted.json").read_text())["report"].get("plasma", {}).get("shots", []))
    groups = {"all shots": d.shots, "not in any fit": [n for n in d.shots if n not in fit], **groups}
    table = {}
    for g, shots in groups.items():
        row = {"n": len(shots)}
        for m in ("0d", "1d"):
            R = [d.rows[m][n] for n in shots]
            W = [cw[n][m] for n in shots if n in cw and m in cw[n]]
            med = lambda v: float(np.median(v)) if len(v) else None
            row[m] = {"ip_rms_kA": med([w["ip_rms_kA"] for w in W]), "ip_bias_kA": med([w["ip_bias_kA"] for w in W]),
                      "u_rms_V": med([w["u_rms_V"] for w in W]), "u_bias_V": med([w["u_bias_V"] for w in W]),
                      "ne_bias_1e18": med([w["ne_bias_1e18"] for w in W if "ne_bias_1e18" in w]),
                      "ip_rms_full_kA": med([r["ip_rms_kA"] for r in R if "ip_rms_kA" in r]),
                      "u_rms_full_V": med([r["u_rms_V"] for r in R if "u_rms_V" in r]),
                      "dt_end_ms": med([r["dt_end_ms"] for r in R if r.get("dt_end_ms") is not None]),
                      "abs_dt_end_ms": med([abs(r["dt_end_ms"]) for r in R if r.get("dt_end_ms") is not None]),
                      "ip_max_err_kA": med([r["ip_max_model_kA"] - r["ip_max_meas_kA"] for r in R]),
                      "fail_model": float(np.mean([r["fail_model"] for r in R])),
                      "pit_mean": med([r["pit"] for r in R if r.get("pit") is not None]) and
                      float(np.mean([r["pit"] for r in R if r.get("pit") is not None]))}
        row["meas_ms_median"] = float(np.median([d.rows["0d"][n]["meas_ms"] for n in shots]))
        table[g] = row
    return table


# ------------------------------------------------------------------------------------------------ figures
def group_bands(ax, d, label=False):
    """Light bands behind the shots of each hardware state (identity also given by the text labels)."""
    runs, cur = [], None
    for i, n in enumerate(d.shots):
        g = d.rows["0d"][n]["group"]
        if cur is None or cur[0] != g:
            cur = [g, i, i]
            runs.append(cur)
        cur[2] = i
    for k, (g, i0, i1) in enumerate(runs):
        if k % 2 == 0:
            ax.axvspan(i0 - 0.5, i1 + 0.5, color="#f0efea", zorder=0, lw=0)
        if label:
            wide = i1 - i0 >= 3
            txt = GROUP_SHORT[g] if wide else GROUP_SHORT[g].replace("stabilization", "stab.")
            ax.text((i0 + i1) / 2, 1.02 if wide or k % 2 == 0 else 1.1, txt, transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8 if wide else 7, color=INK2)


def fig_overview(d, path):
    x = np.arange(len(d.shots))
    fig, axs = plt.subplots(3, 1, figsize=(11, 7.6), sharex=True, gridspec_kw={"hspace": 0.18})
    keys = [("meas_ms", "model_ms", "Plasma duration [ms]"), ("ip_max_meas_kA", "ip_max_model_kA", "Ip max [kA]")]
    for ax, (km, kmod, title) in zip(axs[:2], keys):
        group_bands(ax, d, label=ax is axs[0])
        ax.plot(x, [d.rows["0d"][n][km] for n in d.shots], "o", ms=6.5, color=COL["meas"], label=LABEL["meas"], zorder=4)
        for m, mk, dx in (("0d", "s", -0.16), ("1d", "D", 0.16)):
            ax.plot(x + dx, [d.rows[m][n][kmod] for n in d.shots], mk, ms=5.5, color=COL[m], mec=SURF, mew=1,
                    label=LABEL[m], zorder=3)
        ax.set_ylabel(title)
    group_bands(axs[2], d)
    ne_m = [d.rows["0d"][n].get("ne_mean_meas_1e18", np.nan) for n in d.shots]
    axs[2].plot(x, ne_m, "o", ms=6.5, color=COL["meas"], zorder=4)
    for m, mk, dx in (("0d", "s", -0.16), ("1d", "D", 0.16)):
        v = [d.rows[m][n].get("ne_mean_meas_1e18", np.nan) + d.rows[m][n].get("ne_bias_1e18", np.nan) for n in d.shots]
        axs[2].plot(x + dx, v, mk, ms=5.5, color=COL[m], mec=SURF, mew=1, zorder=3)
    axs[2].set_ylabel("mean $n_e$ (line avg.) [10$^{18}$ m$^{-3}$]")
    axs[0].legend(loc="lower left", ncol=3, bbox_to_anchor=(0, -0.02))
    axs[2].set_xticks(x)
    axs[2].set_xticklabels([str(n) for n in d.shots], rotation=90, fontsize=8)
    axs[2].set_xlabel("shot (2026-11-30)")
    for ax in axs:
        ax.grid(axis="x", visible=False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_traces(d, shots, path):
    fig, axs = plt.subplots(3, len(shots), figsize=(3.2 * len(shots), 7.2), sharex="col",
                            gridspec_kw={"hspace": 0.12, "wspace": 0.28})
    axs = np.atleast_2d(axs)
    for j, n in enumerate(shots):
        s, (tp, ip), (tu, u), (tn, ne) = meas(n)
        tmax = max(s.t_end or 0.03, *(model_end(d, m, n) or 0 for m in ("0d", "1d"))) + 6e-3
        axs[0, j].plot(tp * 1e3, ip / 1e3, color=COL["meas"], lw=2.2, label=LABEL["meas"])
        axs[1, j].plot(tu * 1e3, u, color=COL["meas"], lw=2.2)
        if ne is not None:
            axs[2, j].plot(tn * 1e3, ne / 1e18, color=COL["meas"], lw=2.2)
        for m in ("0d", "1d"):
            t = d.tr(m, n, "t") * 1e3
            axs[0, j].plot(t, d.tr(m, n, "Ip") / 1e3, color=COL[m], label=LABEL[m])
            axs[1, j].plot(t, d.tr(m, n, "U_loop"), color=COL[m])
            axs[2, j].plot(t, ne_live(d, m, n) / 1e18, color=COL[m])
        r = d.rows["0d"][n]
        axs[0, j].set_title(f"#{n}\n{GROUP_SHORT[r['group']]}", loc="left", fontsize=9, linespacing=1.3)
        for ax in axs[:, j]:
            ax.set_xlim(0, tmax * 1e3)
        axs[1, j].set_ylim(0, 20)
        axs[2, j].set_xlabel("t [ms]")
    axs[0, 0].set_ylabel("Ip [kA]")
    axs[1, 0].set_ylabel("U_loop [V]")
    axs[2, 0].set_ylabel("$n_e$ line avg. [10$^{18}$ m$^{-3}$]")
    axs[0, 0].legend(loc="upper left", fontsize=8.5)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_scatter(d, cw, path):
    fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.0), gridspec_kw={"wspace": 0.3})
    ax = axs[0]
    lim = [0, 62]
    ax.plot(lim, lim, color=MUTED, lw=1, ls="--")
    for m, mk in (("0d", "s"), ("1d", "D")):
        ax.plot([d.rows[m][n]["meas_ms"] for n in d.shots], [d.rows[m][n]["model_ms"] for n in d.shots], mk, ms=6,
                color=COL[m], mec=SURF, mew=1, alpha=0.9, label=LABEL[m])
    ax.set(xlim=lim, ylim=lim, xlabel="measured duration [ms]", ylabel="model duration (nominal) [ms]",
           title="Duration")
    ax.legend(loc="upper left")
    groups = list(GROUP_SHORT)
    for ax, key, title, unit in ((axs[1], "ip_bias_kA", "Ip bias, common window", "kA"),
                                 (axs[2], "ne_bias_1e18", "$n_e$ bias, common window", "10$^{18}$ m$^{-3}$")):
        ax.axhline(0, color=MUTED, lw=1)
        for gi, g in enumerate(groups):
            shots = [n for n in d.shots if d.rows["0d"][n]["group"] == g]
            for m, dx, mk in (("0d", -0.15, "s"), ("1d", 0.15, "D")):
                v = [cw[n][m][key] for n in shots if n in cw and m in cw[n] and key in cw[n][m]]
                jit = (np.random.default_rng(gi).random(len(v)) - 0.5) * 0.14
                ax.plot(gi + dx + jit, v, mk, ms=5, color=COL[m], mec=SURF, mew=0.8, alpha=0.85)
                if v:
                    ax.plot([gi + dx - 0.12, gi + dx + 0.12], [np.median(v)] * 2, color=INK, lw=2)
        ax.set_xticks(range(len(groups)))
        ax.set_xticklabels([GROUP_SHORT[g].replace(", ", ",\n") for g in groups], fontsize=8.5)
        ax.set(ylabel=f"model − measured [{unit}]", title=title)
        ax.grid(axis="x", visible=False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_profiles(d, n, path):
    """1D model: T, j, q, n_e against r and t."""
    t = d.tr("1d", n, "prof_t") * 1e3
    r = d.tr("1d", n, "prof_r") * 1e3
    fields = [("prof_T", "$T_e$ [eV]", 1.0), ("prof_j", "j [MA m$^{-2}$]", 1e-6), ("prof_q", "q", 1.0),
              ("prof_ne", "$n_e$ [10$^{18}$ m$^{-3}$]", 1e-18)]
    fig, axs = plt.subplots(1, 5, figsize=(15, 3.4), gridspec_kw={"wspace": 0.45, "width_ratios": [1, 1, 1, 1, 1.1]})
    for ax, (key, lab, sc) in zip(axs[:4], fields):
        z = d.tr("1d", n, key) * sc
        if key == "prof_q":
            z = np.clip(z, 0, 10)
        pc = ax.pcolormesh(t, r, z.T, cmap=BLUE, shading="nearest", rasterized=True)
        cb = fig.colorbar(pc, ax=ax, pad=0.02)
        cb.outline.set_visible(False)
        ax.set(xlabel="t [ms]", title=lab)
        ax.grid(False)
    axs[0].set_ylabel("r [mm]")
    ax = axs[4]
    for m in ("0d", "1d"):
        ax.plot(d.tr(m, n, "t") * 1e3, d.tr(m, n, "li"), color=COL[m], label=LABEL[m])
    ax.set(xlabel="t [ms]", title="internal inductance $l_i$", ylim=(0, 8))
    ax.legend(loc="upper right")
    fig.suptitle(f"#{n}: 1D model profiles", x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK, y=1.04)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------------------------------------ animation
def probe_of(comment):
    """Probe heads named in the discharge comment: [(z sign, r_mm or None)] (upper = +z, bottom = -z)."""
    c = (comment or "").lower()
    if "probehead" not in c:
        return []
    m = re.search(r"\br(\d{2})(?:mm)?\b", c)
    r = float(m.group(1)) if m else None
    out = []
    if "upper-probehead" in c:
        out.append((1, r))
    if "bottom-probehead" in c:
        out.append((-1, r))
    return out


def animate(d, n, path, fps=6):
    s, (tp, ip), (tu, u), (tn, ne) = meas(n)
    pt = d.tr("1d", n, "prof_t")
    rr = d.tr("1d", n, "prof_r")
    rho = np.concatenate([[0], rr / rr[-1]])
    th = np.linspace(0, 2 * np.pi, 97)
    t1 = d.tr("1d", n, "t")
    t0 = d.tr("0d", n, "t")
    shift = {m: (np.interp(pt, d.tr(m, n, "t"), d.tr(m, n, "r_mm")), np.interp(pt, d.tr(m, n, "t"), d.tr(m, n, "z_mm")))
             for m in ("0d", "1d")}
    fields = [("prof_T", "$T_e$ [eV]", 1.0), ("prof_j", "j [MA m$^{-2}$]", 1e-6), ("prof_q", "safety factor q", 1.0),
              ("prof_ne", "$n_e$ [10$^{18}$ m$^{-3}$]", 1e-18)]
    data = {}
    for key, _, sc in fields:
        z = d.tr("1d", n, key) * sc
        z = np.concatenate([z[:, :1], z], axis=1)          # value at the axis = first cell
        if key == "prof_q":
            z = np.clip(z, 0, 8)
        data[key] = z
    vmax = {k: float(np.nanpercentile(v, 99.5)) for k, v in data.items()}
    vmax["prof_q"] = 8.0
    vmax["prof_ne"] = 1.25 * float(np.nanmax(data["prof_ne"]))    # flat by assumption (alpha_n 0): keep it mid-ramp
    probes = probe_of(s.meta.get("comment"))

    fig = plt.figure(figsize=(13, 7.2))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.25, 1], hspace=0.32, wspace=0.18)
    disks = [fig.add_subplot(gs[0, i]) for i in range(4)]
    axI = fig.add_subplot(gs[1, :2])
    axN = fig.add_subplot(gs[1, 2:])
    meshes = []
    TH, RHO = np.meshgrid(th, rho)
    for ax, (key, lab, _) in zip(disks, fields):
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xlim(-VESSEL_MM - 4, VESSEL_MM + 4)
        ax.set_ylim(-VESSEL_MM - 4, VESSEL_MM + 4)
        ax.add_patch(plt.Circle((0, 0), VESSEL_MM, fill=False, color=MUTED, lw=1.5))
        ax.add_patch(plt.Circle((0, 0), A_MM, fill=False, color=INK2, lw=1, ls=(0, (4, 3))))
        ax.set_title(lab, fontsize=10)
        ax.tick_params(labelsize=7.5)
        ax.set_xlabel("R − R$_0$ [mm]", fontsize=8)
        for sgn, r in probes:
            rp = r if r is not None else A_MM
            ax.plot([0, 0], [sgn * VESSEL_MM, sgn * rp], color=INK, lw=3, solid_capstyle="butt")
            ax.text(6, sgn * (rp + 6), f"probe{'' if r else ' (r ?)'}", fontsize=7, color=INK2,
                    va="bottom" if sgn > 0 else "top")
        X = RHO * A_MM * np.cos(TH)
        Z = RHO * A_MM * np.sin(TH)
        m = ax.pcolormesh(X, Z, np.zeros_like(X)[:-1, :-1] * 0, cmap=BLUE, vmin=0, vmax=vmax[key], shading="flat")
        cb = fig.colorbar(m, ax=ax, orientation="horizontal", pad=0.18, fraction=0.05, aspect=25)
        cb.outline.set_visible(False)
        cb.ax.tick_params(labelsize=7.5)
        o0, = ax.plot([], [], color=COL["0d"], lw=1.6, ls=(0, (3, 2)))
        meshes.append([m, o0, ax])
    disks[0].set_ylabel("Z [mm]", fontsize=8)
    for ax in disks[1:]:
        ax.set_yticklabels([])
    axI.plot(tp * 1e3, ip / 1e3, color=COL["meas"], lw=2.2, label=LABEL["meas"])
    axI.plot(t0 * 1e3, d.tr("0d", n, "Ip") / 1e3, color=COL["0d"], label=LABEL["0d"])
    axI.plot(t1 * 1e3, d.tr("1d", n, "Ip") / 1e3, color=COL["1d"], label=LABEL["1d"])
    if ne is not None:
        axN.plot(tn * 1e3, ne / 1e18, color=COL["meas"], lw=2.2)
    for m, tt in (("0d", t0), ("1d", t1)):
        axN.plot(tt * 1e3, ne_live(d, m, n) / 1e18, color=COL[m])
    tmax = max(s.t_end or 0, pt[-1]) * 1e3 + 6
    for ax, lab in ((axI, "Ip [kA]"), (axN, "$n_e$ line avg. [10$^{18}$ m$^{-3}$]")):
        ax.set_xlim(0, tmax)
        ax.set_ylabel(lab)
        ax.set_xlabel("t [ms]")
    axI.legend(loc="upper left", fontsize=8.5)
    curI = axI.axvline(0, color=INK, lw=1)
    curN = axN.axvline(0, color=INK, lw=1)
    r0 = d.rows["0d"][n]
    title = fig.suptitle("", x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK)
    fig.text(0.01, 0.945, f"{GROUP_SHORT[r0['group']]}  ·  measured {r0['meas_ms']:.1f} ms, 0D {r0['model_ms']:.1f} ms, "
             f"1D {d.rows['1d'][n]['model_ms']:.1f} ms  ·  disks: 1D profiles on the 1D column (shifted, radius a − |shift|);"
             " dashed blue: 0D column edge;  dashed grey: limiter", fontsize=8.5, color=INK2)

    def frame(i):
        dr, dz = shift["1d"][0][i], shift["1d"][1][i]
        rad = A_MM - np.hypot(dr, dz)
        X = dr + RHO * rad * np.cos(TH)
        Z = dz + RHO * rad * np.sin(TH)
        d0r, d0z = shift["0d"][0][i], shift["0d"][1][i]
        rad0 = A_MM - np.hypot(d0r, d0z)
        for slot, (key, _, _) in zip(meshes, fields):
            m, o0, ax = slot
            prof = data[key][i]
            cell = 0.5 * (prof[:-1] + prof[1:])
            m.remove()
            slot[0] = ax.pcolormesh(X, Z, np.repeat(cell[:, None], len(th) - 1, axis=1), cmap=BLUE, vmin=0,
                                    vmax=vmax[key], shading="flat", zorder=1)
            o0.set_data(d0r + rad0 * np.cos(th), d0z + rad0 * np.sin(th))
        curI.set_xdata([pt[i] * 1e3] * 2)
        curN.set_xdata([pt[i] * 1e3] * 2)
        title.set_text(f"#{n}   t = {pt[i] * 1e3:5.1f} ms   ·   Ip(1D) {np.interp(pt[i], t1, d.tr('1d', n, 'Ip')) / 1e3:4.1f} kA"
                       f"   ·   q(a) {data['prof_q'][i][-1]:.1f}   ·   $T_e$(0) {data['prof_T'][i][0]:.0f} eV")
        return []

    anim = animation.FuncAnimation(fig, frame, frames=len(pt), blit=False)
    try:
        import imageio_ffmpeg
        plt.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
        anim.save(path.with_suffix(".mp4"), writer=animation.FFMpegWriter(fps=fps, bitrate=1800,
                                                                          extra_args=["-pix_fmt", "yuv420p"]), dpi=100)
        out = path.with_suffix(".mp4")
    except Exception as e:                      # no ffmpeg: GIF
        print("ffmpeg unavailable, GIF:", e)
        anim.save(path.with_suffix(".gif"), writer=animation.PillowWriter(fps=fps), dpi=80)
        out = path.with_suffix(".gif")
    frame(int(len(pt) * 0.6))
    fig.savefig(path.with_name(path.stem + "_still.png"), dpi=110, bbox_inches="tight")
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-11-30")
    ap.add_argument("--shots", nargs="*", type=int, default=[55134, 55146, 55170, 55155])
    ap.add_argument("--anim", nargs="*", type=int, default=[55134, 55146, 55170])
    ap.add_argument("--no-anim", action="store_true")
    a = ap.parse_args()
    d = Day(a.date)
    cw = common_window(d)
    table = group_table(d, cw)
    (d.dir / "summary.json").write_text(json.dumps({"groups": table, "common_window": {str(k): v for k, v in cw.items()}},
                                                   indent=1))
    fig_overview(d, d.dir / "overview.png")
    fig_traces(d, a.shots, d.dir / "traces.png")
    fig_scatter(d, cw, d.dir / "bias.png")
    fig_profiles(d, a.anim[0], d.dir / f"profiles_{a.anim[0]}.png")
    print(json.dumps(table, indent=1))
    if not a.no_anim:
        for n in a.anim:
            print("animation", animate(d, n, d.dir / f"poloidal_{n}"))


if __name__ == "__main__":
    main()
