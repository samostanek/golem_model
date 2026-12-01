"""Figures for docs/model_report.html (run from golem_model/: python docs/make_report_figures.py).

Reads gm/fitted.json, results/validation.json and the cached shots; writes docs/fig/*.png and docs/fig/numbers.json.
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import calibrate as C                                   # noqa: E402
from gm.montecarlo import run_many                      # noqa: E402
from gm.params import default_params                    # noqa: E402
from gm.shots import load                               # noqa: E402
from gm.simulate import run                             # noqa: E402

FIG = ROOT / "docs" / "fig"
MEAS, MODEL, BAND = "#222222", "#1f6fb4", "#9cc3e6"
ACC = "#d9822b"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130,
                     "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False})


def shot_run(n, record_ms=None):
    s = load(n)
    sc, _ = C.as_run(s, C.scenario_of(s))
    if record_ms:
        sc.record_ms = record_ms
    return s, run(sc, C.shot_params(C.params(), n), h=C.H)


def fig_core():
    P = C.params().machine
    phi = np.linspace(0, 0.24, 400)
    lam = P.Lam0 / (1 + (phi / P.phi_s) ** P.phi_k) + P.Lam_air
    F = np.concatenate([[0], np.cumsum(np.diff(phi) / lam[1:])])
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6))
    ax[0].plot(F / 1e3, phi, color=MODEL)
    ax[0].set_xlabel(r"magnetizing ampere-turns $F$ [kA·turn]")
    ax[0].set_ylabel(r"core flux $\varphi$ [V·s]")
    ax[0].axhline(C.params().plasma.phi_quench, color=ACC, ls="--", lw=1)
    ax[0].text(0.3, C.params().plasma.phi_quench + 0.004, "median quench flux", color=ACC, fontsize=8)
    ax[0].set_xlim(0, F[phi <= 0.22][-1] / 1e3)
    ax[1].semilogy(phi, lam * 1e6, color=MODEL)
    ax[1].set_xlabel(r"core flux $\varphi$ [V·s]")
    ax[1].set_ylabel(r"$d\varphi/dF$ [µWb per A·turn]")
    ax[1].axvline(P.phi_s, color="grey", lw=0.8, ls=":")
    ax[1].text(P.phi_s + 0.003, lam.max() * 0.4 * 1e6, r"$\varphi_s$", color="grey")
    fig.tight_layout()
    fig.savefig(FIG / "core.png")


EXAMPLES = [(55094, "#55094: record, 775/320 V, 12 mPa, both stabilizations (Session 4809)"),
            (54739, "#54739: 1200/450 V, 10 mPa, no stabilization (Session 4774, before bake)"),
            (55074, "#55074: 800/320 V, 10 mPa, no stabilization (Session 4809)"),
            (55039, "#55039: 1200/550 V, 8 mPa, no stabilization, 15 kA (Session 4807)")]


def fig_examples():
    fig, axs = plt.subplots(len(EXAMPLES), 3, figsize=(7.6, 2.0 * len(EXAMPLES)), sharex="row")
    rows = []
    for (n, title), ax in zip(EXAMPLES, axs):
        s, r = shot_run(n)
        tp, ip = s.signal("Ip")
        tu, u = s.signal("U_loop")
        tn = np.arange(0, s.signal("Ip")[0][-1], 0.2e-3)
        ne = C.measured_ne(n, tn)
        ax[0].plot(tp * 1e3, ip / 1e3, color=MEAS, lw=0.9, label="measured")
        ax[0].plot(r.t * 1e3, r.traces["Ip"] / 1e3, color=MODEL, lw=1.2, label="model")
        ax[1].plot(tu * 1e3, u, color=MEAS, lw=0.6)
        ax[1].plot(r.t * 1e3, r.traces["U_loop"], color=MODEL, lw=1.2)
        if ne is not None:
            k = (tn > (s.t_start or 0)) & (tn < (s.t_end or tn[-1]) + 2e-3)
            ax[2].plot(tn[k] * 1e3, ne[k] / 1e18, color=MEAS, lw=0.9)
        kk = r.traces["Ip"] > 200
        ax[2].plot(r.t[kk] * 1e3, r.traces["ne"][kk] / 1e18, color=MODEL, lw=1.2)
        for a in ax:
            if s.t_end:
                a.axvline(s.t_end * 1e3, color=MEAS, lw=0.6, ls=":")
            if r.t_end:
                a.axvline(r.t_end * 1e3, color=MODEL, lw=0.6, ls=":")
        ax[0].set_ylabel(r"$I_p$ [kA]")
        ax[1].set_ylabel(r"$U_\mathrm{loop}$ [V]")
        ax[1].set_ylim(-2, 15)
        ax[2].set_ylabel(r"$n_e$ [10¹⁸ m⁻³]")
        ax[0].set_title(title, loc="left", fontsize=8.5)
        rows.append({"shot": n, "meas_end_ms": round(s.t_end * 1e3, 1) if s.t_end else None,
                     "model_end_ms": round(r.t_end * 1e3, 1) if r.t_end else None, "end_reason": r.end_reason,
                     "Ip_max_meas": round(float(ip.max()) / 1e3, 2), "Ip_max_model": round(float(r.traces["Ip"].max()) / 1e3, 2)})
    axs[0][0].legend(loc="lower center", fontsize=8)
    for a in axs[-1]:
        a.set_xlabel("t [ms]")
    for row in axs:
        for a in row:
            a.set_xlim(0, 70)
    fig.tight_layout()
    fig.savefig(FIG / "examples.png")
    return rows


DENSITY = [(54785, "Session 4777 (early Nov)"), (54741, "Session 4774 (early Nov)"), (55094, "Session 4809 (after bake)"),
           (55120, "Session 4813 (after bake)")]


def fig_density():
    fig, axs = plt.subplots(1, 4, figsize=(7.6, 2.6), sharey=True)
    for (n, lab), ax in zip(DENSITY, axs):
        s, r = shot_run(n)
        tn = np.arange(0, s.signal("Ip")[0][-1], 0.2e-3)
        ne = C.measured_ne(n, tn)
        k = (tn > s.t_start) & (tn < s.t_end)
        ax.plot(tn[k] * 1e3, ne[k] / 1e18, color=MEAS, lw=0.9, label="interferometer")
        kk = (r.traces["Ip"] > 200)
        ax.plot(r.t[kk] * 1e3, r.traces["ne"][kk] / 1e18, color=MODEL, lw=1.3, label="model")
        ax.set_title(f"#{n}\n{lab}", fontsize=8)
        ax.set_xlabel("t [ms]")
    axs[0].set_ylabel(r"$n_e$ [10¹⁸ m⁻³]")
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "density.png")


def fig_confinement():
    """Per-shot log confinement factor (stage wall) vs measured flat-top ne_lav; the legacy model's factors are in
    docs/fig/legacy_wall.json when present (fill-pressure density, tau_E ~ n q^2.07)."""
    rep = json.loads(C.FITTED.read_text())["report"]["wall"]["shot_log_factor"]
    leg_f = FIG / "legacy_wall.json"
    leg = json.loads(leg_f.read_text()) if leg_f.exists() else {}
    xs, ys, yl, ses = [], [], [], []
    for k, z in rep.items():
        n = int(k)
        s = load(n)
        t = np.arange(s.t_start + 5e-3, s.t_end - 2e-3, 0.5e-3)
        ne = C.measured_ne(n, t) if len(t) > 4 else None
        if ne is None:
            continue
        xs.append(float(np.median(ne)) / 1e18)
        ys.append(z)
        yl.append(leg.get(k))
        ses.append(C.session_map().get(n))
    xs, ys = np.array(xs), np.array(ys)
    late = np.array([(k or 0) >= 4809 for k in ses])
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
    if leg:
        yl = np.array([v if v is not None else np.nan for v in yl])
        ax[0].scatter(xs[late], yl[late], s=10, color=MODEL, label="Sessions ≥ 4809 (after the late-Nov bake)")
        ax[0].scatter(xs[~late], yl[~late], s=10, color=ACC, label="earlier Sessions")
        ax[0].set_title(r"density from the fill, $\tau_E \propto n\, q^{2.07}$", fontsize=8.5)
        ax[0].legend(fontsize=7.5, loc="lower left")
    ax[1].scatter(xs[late], ys[late], s=10, color=MODEL)
    ax[1].scatter(xs[~late], ys[~late], s=10, color=ACC)
    ax[1].set_title(r"particle balance, $\tau_E \propto n^{0.48} q^{0.28}$ (current)", fontsize=8.5)
    for a in ax:
        a.set_xscale("log")
        a.set_xlim(0.5, 12)
        a.set_xlabel(r"measured flat-top $n_{e,\mathrm{lav}}$ [10¹⁸ m⁻³]")
        a.axhline(0, color="grey", lw=0.8)
    ax[0].set_ylabel(r"per-shot ln($C_\tau$ factor)")
    fig.tight_layout()
    fig.savefig(FIG / "confinement.png")
    return {"n": int(len(ys)), "sd_now": float(np.std(ys)),
            "sd_legacy": float(np.nanstd(yl)) if leg else None}


def _mc_chunk(args):
    P, seed, n = args
    runs = run_many(C.repeat_scenario(), n, P, seed=seed)
    t = np.arange(0, 0.070, 0.25e-3)
    M = np.array([np.where(t <= (r.t_end if r.t_end else r.t[-1]), np.interp(t, r.t, r.traces["Ip"]), 0.0) for r in runs])
    return M, [r.duration_ms for r in runs]


def fig_repeats(pool):
    P = C.repeat_params(C.params())
    out = pool.map(_mc_chunk, [(P, 3000 + j, 30) for j in range(8)])
    M = np.concatenate([o[0] for o in out])
    d = np.concatenate([o[1] for o in out])
    t = np.arange(0, 0.070, 0.25e-3)
    Mm, ends = C.repeat_envelope(t)
    dm = np.sort([load(k).duration_ms for k in C.REPEATS])
    fig, ax = plt.subplots(1, 2, figsize=(7.6, 2.8), gridspec_kw={"width_ratios": [1.6, 1]})
    ax[0].fill_between(t * 1e3, np.percentile(M, 10, 0) / 1e3, np.percentile(M, 90, 0) / 1e3, color=BAND, alpha=0.7,
                       label="model 10–90 %")
    ax[0].plot(t * 1e3, np.median(M, 0) / 1e3, color=MODEL, lw=1.3, label="model median")
    for i, row in enumerate(Mm):
        ax[0].plot(t * 1e3, row / 1e3, color=MEAS, lw=0.6, alpha=0.8, label="14 measured repeats" if i == 0 else None)
    ax[0].set_xlabel("t [ms]")
    ax[0].set_ylabel(r"$I_p$ [kA]")
    ax[0].legend(fontsize=7.5, loc="upper right")
    ax[1].step(np.sort(d), np.arange(1, len(d) + 1) / len(d), color=MODEL, where="post", label=f"model ({len(d)} copies)")
    ax[1].step(dm, np.arange(1, len(dm) + 1) / len(dm), color=MEAS, where="post", label="measured (14)")
    ax[1].set_xlabel("plasma duration [ms]")
    ax[1].set_ylabel("cumulative fraction")
    ax[1].legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "repeats.png")
    return {"model_median_ms": float(np.median(d)), "meas_median_ms": float(np.median(dm)),
            "model_fail10": float(np.mean(d < 10)), "meas_fail10": float(np.mean(dm < 10))}


def fig_validation():
    v = json.loads((ROOT / "results" / "validation.json").read_text())
    rows = [r for r in v["rows"] if not r.get("note")]
    fig, ax = plt.subplots(1, 3, figsize=(7.8, 2.7))
    for r in rows:
        if r.get("ip_rms_kA") is None:
            continue
        c = MEAS if r["calibration"] else (MODEL if (r["session"] or 0) >= 4809 else ACC)
        ax[0].scatter(r["ip_max_meas_kA"], r["ip_max_model_kA"], s=7, color=c)
        if r.get("dt_end_ms") is not None and not r.get("truncated"):
            ax[1].scatter(r["meas_ms"], r["meas_ms"] + r["dt_end_ms"], s=7, color=c)
    for a, lim in ((ax[0], 20), (ax[1], 70)):
        a.plot([0, lim], [0, lim], color="grey", lw=0.8)
        a.set_xlim(0, lim)
        a.set_ylim(0, lim)
    ax[0].set_xlabel(r"measured $I_{p,\max}$ [kA]")
    ax[0].set_ylabel(r"model $I_{p,\max}$ [kA]")
    ax[1].set_xlabel("measured duration [ms]")
    ax[1].set_ylabel("model duration [ms]")
    ax[0].scatter([], [], color=MODEL, s=7, label="held out, Session ≥ 4809")
    ax[0].scatter([], [], color=ACC, s=7, label="held out, earlier")
    ax[0].scatter([], [], color=MEAS, s=7, label="calibration shots")
    ax[0].legend(fontsize=7, loc="upper left")
    pit = np.array([r["pit"] for r in rows if r.get("pit") is not None and not r["calibration"]])
    ax[2].hist(pit, bins=np.linspace(0, 1, 11), color=BAND, edgecolor=MODEL)
    ax[2].axhline(len(pit) / 10, color=MEAS, lw=0.8, ls="--")
    ax[2].set_xlabel("fraction of model copies ending\nbefore the measured end (PIT)")
    ax[2].set_ylabel("held-out shots")
    fig.tight_layout()
    fig.savefig(FIG / "validation.png")
    return v["groups"]


def fig_failures():
    rep = json.loads(C.FITTED.read_text())["report"]
    rows = (rep.get("joint") or {}).get("after", {}).get("fail_by_session") or []
    bd = rep.get("breakdown", {}).get("bins", {}).get("shorter_than_5_ms", [])
    fig, ax = plt.subplots(1, 2, figsize=(7.6, 2.7))
    if rows:
        k = np.arange(len(rows))
        meas = np.array([r[2] for r in rows])
        n = np.array([r[1] for r in rows])
        se = np.sqrt(np.maximum(meas * (1 - meas), 1 / n) / n)
        ax[0].errorbar(k, meas, yerr=se, fmt="o", color=MEAS, ms=3, lw=0.8, label="measured ± binomial se")
        ax[0].plot(k, [r[3] for r in rows], "s", color=MODEL, ms=4, label="model (Session factor)")
        ax[0].set_xticks(k, [str(r[0]) for r in rows], rotation=60, fontsize=7)
        ax[0].set_ylabel("failures (< 10 ms)")
        ax[0].set_ylim(0, 0.65)
        ax[0].set_xlabel("Session")
        ax[0].legend(fontsize=7.5)
    u = [r for r in bd if r["by"] == "U_CD_final"]
    if u:
        x = np.arange(len(u))
        ax[1].bar(x - 0.2, [r["measured"] for r in u], 0.4, color=MEAS, label="measured", yerr=[r["binomial_se"] for r in u])
        ax[1].bar(x + 0.2, [r["model"] for r in u], 0.4, color=MODEL, label="model")
        ax[1].set_xticks(x, [f"{r['lo']:g}–{r['hi']:g}".replace("–10000", "+") for r in u], fontsize=7)
        ax[1].set_xlabel(r"reached $U_\mathrm{cd}$ [V]")
        ax[1].set_ylabel("failures (no plasma or < 5 ms)")
        ax[1].legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIG / "failures.png")
    return {"by_session": rows, "by_U": u}


def fig_sessions():
    rep = json.loads(C.FITTED.read_text())["report"]
    inv = rep["density"]["session_wall_inventory_1e18"]
    conf = rep["plasma"]["log_C_tau_by_session"]
    imp = (rep.get("joint") or {}).get("session_log_f_imp") or {}
    keys = sorted(inv, key=int)
    fig, ax = plt.subplots(1, 3, figsize=(7.8, 2.5), sharex=True)
    x = np.arange(len(keys))
    ax[0].bar(x, [inv[k] for k in keys], color=MODEL)
    ax[0].set_ylabel(r"wall inventory $Q_0$ [10¹⁸ m⁻³]")
    ax[1].bar(x, [conf.get(k, 0) for k in keys], color=MODEL)
    ax[1].set_ylabel(r"ln($C_\tau$ factor)")
    ax[2].bar(x, [imp.get(k, np.nan) for k in keys], color=ACC)
    ax[2].set_ylabel(r"ln($f_\mathrm{imp}$ factor)")
    for a in ax:
        a.set_xticks(x, keys, rotation=70, fontsize=6.5)
        a.set_xlabel("Session")
    fig.tight_layout()
    fig.savefig(FIG / "sessions.png")


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    nums = {}
    fig_core()
    nums["examples"] = fig_examples()
    fig_density()
    nums["confinement"] = fig_confinement()
    with Pool(8) as pool:
        nums["repeats"] = fig_repeats(pool)
    nums["validation"] = fig_validation()
    nums["failures"] = fig_failures()
    fig_sessions()
    (FIG / "numbers.json").write_text(json.dumps(nums, indent=1, default=float))
    print(json.dumps({k: v for k, v in nums.items() if k != "validation"}, indent=1, default=float)[:3000])
