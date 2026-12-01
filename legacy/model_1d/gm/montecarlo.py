"""Shot-to-shot scatter: the same request gave 4.5-58.8 ms on #55105-#55118.

What varies from shot to shot in the model (all assumed distributions, set by
calibrate.py stage 'scatter' to reproduce the repeat set):
  - wall state: f_imp lognormal around its fitted value (burn-through failures). 0D since 2026-12-02 (tau_imp_shot
    > 0): the drawn factor is the shot's impurity excess at breakdown and relaxes to the Session's f_imp with
    tau_imp_shot, so it decides burn-through without setting the flat-top Zeff (the drawn factor kept for the whole
    shot made the repeat recipe's Ip max spread 4-10 kA against 6.8-8.6 kA measured)
  - bank voltage reached: +-2 % (U_CD_final spread 289-322 V for 320 V requested)
  - random MHD disruptions at hazard_base (+ more at low q), through the rng
  - 0D since 2026-12-02: the ramp-up fast quench, hazard_startup over the first t_hazard_startup (the repeat set's
    burn-through failures; the Session's factor on it from stage joint, drawn with hazard_startup_sigma_session for an
    unknown Session)
  - confinement C_tau lognormal with C_tau_sigma (since 2026-11-30): the same recipe gave loop resistances
    1.7x apart (#55094 vs #55105); stage plasma fits one factor per shot, stage scatter the spread
  - the flux at which the shot quenches as the core saturates (gm/plasma.py, phi_quench), through the rng
  - with session_known=False (a Session whose wall state is not known, e.g. any future one; 2026-11-30 round 3):
    also the Session's confinement factor (C_tau_sigma_session), wall inventory (wall_inventory_sigma) and impurity
    factor (f_imp_sigma_session)
"""
import numpy as np

from .simulate import run


def spread_params(P, rng, f_imp_sigma, session_known=True):
    z = float(rng.normal(0.0, f_imp_sigma))
    c = P.plasma.C_tau * float(np.exp(rng.normal(0.0, P.plasma.C_tau_sigma)))
    if P.plasma.tau_imp_shot > 0 and P.plasma.plasma_model == 0:
        # 0D since 2026-12-02: the drawn excess acts at breakdown and relaxes to the Session's f_imp (gm/plasma.py)
        f, kw = P.plasma.f_imp, {"f_imp_shot_z": z, "C_tau": c}
    else:
        f = P.plasma.f_imp * float(np.exp(z))
        kw = {"f_imp": f, "C_tau": c}
    if not session_known:          # drawn after the within-Session spread, so session_known=True keeps its random stream
        kw["C_tau"] = c * float(np.exp(rng.normal(0.0, P.plasma.C_tau_sigma_session)))
        kw["wall_inventory"] = P.plasma.wall_inventory * float(np.exp(rng.normal(0.0, P.plasma.wall_inventory_sigma)))
        kw["f_imp"] = f * float(np.exp(rng.normal(0.0, P.plasma.f_imp_sigma_session)))
        if P.plasma.hazard_startup_sigma_session > 0:      # 0D since 2026-12-02; drawn last, so older streams are kept
            kw["hazard_startup"] = P.plasma.hazard_startup * float(np.exp(rng.normal(0.0, P.plasma.hazard_startup_sigma_session)))
    return P.updated(**kw)


def run_many(sc, n, P, seed=0, f_imp_sigma=None, h=25e-6, session_known=True, per_copy=False):
    """Run n randomized copies of scenario sc. Returns a list of Result. session_known=False adds the spread between
    Sessions (wall state) to the within-Session one. per_copy=True (2026-12-02, stage joint only): each copy draws
    from its own stream (SeedSequence(seed).spawn(n)), so copy i keeps its draws when another copy lives longer or
    shorter; with the one shared stream (default, every other caller) any change in one copy's life reshuffles the
    draws of all later copies, which made stage joint's objective jump by +-10 between neighbouring constants."""
    from dataclasses import replace
    sigma = f_imp_sigma if f_imp_sigma is not None else P.plasma.f_imp_sigma
    rng = np.random.default_rng(seed)
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(n)] if per_copy else None
    out = []
    for i in range(n):
        if streams is not None:
            rng = streams[i]
        Pi = spread_params(P, rng, sigma, session_known)
        sci = replace(sc, bank_reach=sc.bank_reach * float(1 + rng.normal(0, 0.02)))
        out.append(run(sci, Pi, h=h, rng=rng))
    return out


def stats(results):
    d = np.array([r.duration_ms for r in results])
    ip = np.array([r.summary.get("Ip_max_kA", 0.0) or 0.0 for r in results])
    reasons = {}
    for r in results:
        reasons[r.end_reason] = reasons.get(r.end_reason, 0) + 1
    return {
        "n": len(d),
        "duration_median_ms": round(float(np.median(d)), 1),
        "duration_p10_ms": round(float(np.percentile(d, 10)), 1),
        "duration_p90_ms": round(float(np.percentile(d, 90)), 1),
        "duration_max_ms": round(float(d.max()), 1),
        "short_fraction": round(float(np.mean(d < 10)), 2),
        "Ip_max_median_kA": round(float(np.median(ip)), 2),
        "end_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
    }
