# Legacy: the 1D plasma model (frozen 2026-12-02)

**Not maintained.** Since 2026-12-02 work on the GOLEM discharge model is 0D only (`golem_model/`, see its README).
This folder keeps the 1D plasma for reference and in case it is needed again. It is a frozen, runnable copy of the
**whole** model as it stood when the 1D work stopped, because the 1D plasma subclasses the 0D one and shares its
parameters, circuit, calibration and Session machinery: it would not survive changes to the active 0D code.

## What is here

| Path | What |
|---|---|
| `gm/` | the model package at the freeze, with `gm/plasma1d.py` (`Plasma1D`), the `plasma_model` switch, the 1D parameters and `values_1d()` in `gm/params.py` |
| `gm/fitted.json` | the 0D constants at the freeze (md5 `9fe9296b…`, the "final 0D constants" of the write-up below) |
| `gm/fitted_1d.json` | the 1D overlay: step-1 constants with `chi_norm` 0 (md5 `007dfd2a…`) |
| `calibrate.py` | all stages, including the 1D ones: `plasma1d`, `wallgas`, `session1d`, and stage `joint` under `GM_PLASMA_MODEL=1` |
| `validate.py` | held-out validation with `--model 0d\|1d` |
| `validate_day.py`, `plot_day.py` | 0D vs 1D on one day's shots, with profile plots and poloidal animations (`results/day_2026-11-30/`) |
| `explore_1d.py` | 0D vs 1D variants on the stage-plasma shots (round 4) |
| `test_model.py` | the 25 checks at the freeze, 6 of them for the 1D plasma |
| `analysis/` | the 1D analyses: `paired_phase.py`, `paired.py`, `fit_1d.py`, `p0d.py`, `fail_model.py`, `fail_shape.py`, `shot_trace.py`, `yield_scan.py`, `yield_traces.py` |
| `results/` | 1D results moved out of the active tree: `validation_1d.json`, `paired_phase*.json`, `day_2026-11-30/`, and in `results/history/` every `fitted_1d_*`, `validation_1d_*` and the 1D fit logs |
| `data` | symlink to `../../data` (the shared shot cache) |

Not copied: the 0D-only scripts (`build_flattop.py`, `run_proposal.py`, `fetch_shots.py`, …) and the 0D analyses. The
research notes behind the 1D design stay in `../../docs/research/` (`design-takeaways.md`, `verified-*.md`,
`transport-codes-numerics.md`).

## Running it

Run everything **from this folder**, so that `import gm` picks up this copy and the relative `results/` paths land here:

```bash
cd golem_model/legacy/model_1d
python test_model.py                                   # 25 checks (25 pass at the freeze)
python validate.py --model 1d --mc 24                  # -> results/validation_1d.json
GM_PLASMA_MODEL=1 python calibrate.py plasma1d         # 1D stages write gm/fitted_1d.json; wallgas, session1d likewise
python analysis/paired_phase.py --out paired_phase_check.json    # 0D vs 1D on the 102 held-out shots, by phase
python validate_day.py run --model 1d --date 2026-11-30 && python plot_day.py
```

`GM_PLASMA_MODEL=1` makes `calibrate.params()` (and the spawned pool workers) use the 1D plasma with
`gm/fitted_1d.json` on top. `GM_FITTED` / `GM_FITTED_1D` pin the constants a run reads to other files.

## State at the freeze

- **Held out, the 1D model does not beat 0D.** 102 held-out shots, nominal runs, the final 0D constants, paired per
  shot: step 1 (`chi_norm` 0, the overlay kept here) is even with 0D in U_loop (57/45, p 0.79) and slightly behind in
  Ip (41/60, p 0.004). Median Ip rms 0.915 kA (0D 0.893), U_loop rms 1.80 V (0D 1.49).
- **The refit loop** wallgas → session1d → plasma1d on the final 0D constants did not converge (C_tau 2.45 → 2.58 →
  2.73, `wall_O_ratio` drifting to the grid edge) and its pass-2 constants were worse held out. It was stopped
  during pass 3 (`results/history/fitted_1d_loop3_stopped_midway.json`).
- **Open when it stopped:** task #4 (the 1D ramp U_loop excess and the flat-top Ip bias) and #5 (a converged 1D refit
  on the final 0D constants); `IMPROVEMENTS.md` and `docs/research/design-takeaways.md` §6 list the planned steps.
- Its wall-gas constants (`inv_first` 2.0, `inv_kc` 2.0, `wall_O_ratio` 0.015) were fitted on earlier 0D constants.

## History (moved from the main README on 2026-12-02)

The sections below are the original write-ups, unchanged. Paths in them (`gm/…`, `results/…`, `analysis/…`) are
relative to the model root; for the 1D files that root is now this folder. Where they say "0D" they mean the 0D model
as it was then.

## 2026-11-30 (round 4): a 1D plasma where it pays

Plan: `~/.claude/plans/generic-launching-kettle.md`. New `gm/plasma1d.py` (`Plasma1D`, `plasma_model` 1). It is a
cylindrical, flux-surface-averaged plasma on 40 cells and evolves two profiles:
- the enclosed current I(r), with Spitzer η(r) = Z_eff/(1544 T^1.5) (the KB canonical form) and I(a) = Ip − I_re from the
  circuit;
- T(r), with ohmic heating ηj², coronal line radiation n_e² f_imp L_z(T(r)), ionization, and conduction χ(r) =
  χ0(1 + chi_shape·x²) with T(a) = `Te_edge`.

χ0 = a²/(5.78 τ_E) every step, so the 0D confinement scaling keeps its meaning. Density, neutrals and the wall stay the
0D particle balance (n_e(r) shape `alpha_n`, flat by default). Breakdown, circuit, position, termination, runaways
and the Monte Carlo stay 0D.

The circuit sees R = P_Ω/I² and L = μ0R0(ln 8R0/a − 2 + l_i/2), with l_i from B_θ(r).

The 0D model is unchanged and still the default: `Plasma0D.step` only moved its breakdown state and its energy and
particle core into `_start_plasma`, `_core` and `_equilibrium_and_end`; the results are bit-identical. New traces for
both models: `li`, `Te_avg`, `q0`, `U_a` (1D). 1D runs also return `res.profiles` (T, j, q, n_e every 1 ms).

**Cost.** 0.35–0.5 s per discharge (0D 0.04 s). Three things make this possible:
- implicit current and conduction solves (LAPACK `dgtsv`);
- neutral depletion implicit;
- a sub-cycle limited by the change of the stored energy, not by conduction.

**Tests** (22, was 17), all within 0.5 % of the analytic values:
- a J1 current mode decays at ηk²/μ0;
- a J0 temperature mode decays at χ·2.405²/a²;
- at fixed Ip the current relaxes to a uniform E;
- the relaxed resistance equals 2πR0/(πa²⟨σ⟩) for the prescribed profile, and l_i = ln(1.65 + 0.89ν_j)
  (IAEA *Fusion Physics* PDF p. 259, read from the page image);
- the Poynting balance U_a·Ip = P_Ω + d(½L_iIp²)/dt holds within 3 % in a full discharge.

### What 1D says about l_i0 = 6

The 0D fit needs l_i ≈ 5–7 for the whole ramp-up (refitted on the 10 stage-plasma shots, l_i0 7.0 with τ_li at
its 0.1 s bound). By the book's l_i(ν_j) this is a current channel about 4 mm wide.

The 1D plasma cannot hold a channel that narrow. A narrow initial channel (`j0_width` 0.05) spreads within
microseconds, and a cold, strongly conducting edge raises l_i only to about 2. What l_i stood for is resistance
instead: a narrow hot core with a high Z_eff. With that, the 1D model fits the ramp-up with a physical l_i of about 1.8.

### Calibration: stage `plasma1d`

Stage `plasma1d` is new. It writes `gm/fitted_1d.json` and never touches `gm/fitted.json`. It fits C_tau, q_exp, f_imp
and chi_shape on `PLASMA_SHOTS`, with η at Spitzer (`eta_mult` 1) and `Te_edge` held at 3 eV. Left free, `Te_edge` runs
to its 0.3 eV bound; with that value, 75 of 181 validation shots collapse in burn-through. The 0D Session factors are
applied as they are.

| 10 stage-plasma shots, median | Ip rms, ramp (20 ms) | Ip rms, after | U rms, ramp | U rms, all |
|---|---|---|---|---|
| 0D, `gm/fitted.json` | 0.60 kA | 1.40 kA | 0.90 V | 0.84 V |
| 0D refitted on these shots (C_tau, q_exp, f_imp, l_i0, τ_li) | 0.22 | 1.23 | 0.57 | 0.90 |
| 1D, stage `plasma1d` (C_tau, q_exp, f_imp, chi_shape) | 0.24 | 1.20 | 0.71 | 0.92 |

#55094 at +5 ms: measured 2.10 kA and 3.28 V; 0D 2.12 kA, 3.35 V with l_i 5.2; 1D 2.17 kA, 3.63 V with l_i 1.8.

The fit leans on bounds and is degenerate. Ip and U_loop pin only the resistance and the inductance over time, not
the profile shape:
- chi_shape is at its bound of 8;
- f_imp is 0.65, so Z_eff ≈ 5;
- q_exp ≈ 0;
- C_tau is 20, which is not comparable with the 0D C_tau because the core is hotter;
- with `eta_mult` free, η goes to 3× Spitzer (also at its bound).

No GOLEM measurement separates Z_eff from the profile shape in the Conductor era: no bolometer, no T_e(r), no MHD ring.

### Held-out validation, `validate.py --model 1d` (24 copies, Session known)

| | 0D (`results/validation.json`) | 1D (`results/validation_1d.json`) |
|---|---|---|
| held out: Ip rms median | 1.11 kA | 1.13 kA |
| held out: U_loop rms median | 2.01 V | 1.85 V |
| held out: end − measured, median | +4.1 ms | +4.2 ms |
| held out: model failures (measured 4.7 %) | 14.1 % | 1.6 % |
| held out: PIT mean / KS | 0.35 / 0.32 | 0.35 / 0.34 |
| calibration shots: Ip rms median | 1.86 kA | 1.03 kA |

The termination and scatter constants are the 0D ones (stage joint). Repeat set (#55105–#55118 recipe, 240 copies,
measured 21 % failures): 0D 15 %, 1D 2.9 %. In 1D the line radiation sits in the cold edge shell, and the core burns
through regardless.

### Gate (plan step 3/4) and status

**Ramp-up without l_i0/τ_li: yes.** Ip as good as the refitted 0D model; U_loop 0.14 V worse in the ramp.

**Held-out Ip: not worse** (+2 %, within noise); U_loop and the calibration shots are better.

**f_imp tension: not resolved, reversed.** One f_imp now fits Ip and U_loop (0.65), but with it burn-through fails too
rarely. To fix it, stage joint's Lz_peak and f_imp_sigma must be refitted with the 1D Monte Carlo (≈ 20 s per
evaluation).

**Not adopted as the default** (`plasma_model` stays 0). Not done yet:
- the 1D joint refit;
- 1D closures for 0D (plan step 5);
- the JAX port (step 6);
- report figures.

The 1D code is written for the JAX port: array code, no branches on cell values, one tridiagonal helper. The adaptive
sub-cycle remains and would become a `lax.while_loop`.

**Tools:**
- `explore_1d.py`: per-shot comparison of 0D and 1D, with `--set` overrides;
- `calibrate.py plasma1d`: the stage above (not part of a plain `calibrate.py` run);
- `validate.py --model 1d`.

The free-`Te_edge` fit is in `results/history/fitted_1d_te_edge_free.json`; the code copies from before this round were
scratch only and are not kept.

### Round 4b (2026-12-01): the 1D joint fit, and why it stops at the failure term

`calibrate.py joint` is now 1D-aware. With `GM_PLASMA_MODEL=1` it does three things differently:
- it fits only `JOINT1D_NAMES` (Lz_peak, f_imp_sigma, hazard_base), keeping the position and quench constants at their
  0D joint values;
- it saves to `gm/fitted_1d.json` through `save_1d`, which merges, as does stage `plasma1d` now;
- `shot_params` reads the Session f_imp factors of the 1D joint fit once one exists.

The 0D path is unchanged.

**Cost.** In 1D, one evaluation of the all-Session failure term (262 shots × 7 f_imp factors × 8 copies) takes 505 s,
against 18 s for the repeat-set Monte Carlo. A full pattern search would take 4–6 h.

**Failure term at the stage-plasma1d constants: model failure rates too low.** J_fail is 78.7. The model gives 3–20 %
failures where the 13 Sessions measured 0–44 %, even with the Session's f_imp raised 3× (w = 1.1). In 1D, burn-through
barely responds to f_imp.

**The cheap test first.** For each fixed Lz_peak, refit stage plasma1d's constants, then run the repeat-set Monte Carlo
(240 copies; measured: 21 % failures, peak Ip 7.6 kA):

| Lz_peak [W m³] | f_imp | C_tau | chi_shape | Ip/U cost | ramp-up Ip rms | repeat failures | peak Ip |
|---|---|---|---|---|---|---|---|
| 1.34e-31 (0D value) | 0.65 | 20.2 | 8 (bound) | 16.9 | 0.24 kA | 2.9 % | 7.7 kA |
| 6e-31 | 0.37 | 18.2 | 8 | 19.3 | 0.37 | 1.3 % | 7.6 |
| 1.2e-30 | 0.67 | 20.9 | 8 | 21.1 | 0.42 | 1.7 % | 7.7 |
| 2.4e-30 | 1.63 | 28.7 | 8 | 21.6 | 0.43 | 15.8 % | 8.0 |

Without the refit, raising Lz_peak does produce failures (14.6 % at 1.2e-30) but drops the repeat set's peak Ip to
6.6 kA. With the refit, f_imp and C_tau win the core back and the failures disappear. Getting close to 21 % takes
f_imp 1.6, i.e. more impurity ions than electrons, at a worse Ip/U_loop fit.

**Why.** In 1D the ohmic current concentrates where the plasma is hottest and heats it further, and the line radiation
sits in the cold edge shell. A core channel burns through where a volume-averaged plasma would collapse. The burn-through
failures GOLEM shows (21 % on the repeat set, 0–44 % per Session) therefore need a loss this 1D model does not
have:
- volume radiation in the first milliseconds, before the profiles separate (T ≈ Te_bd everywhere);
- neutral-dominated losses;
- or a failure that is not radiative at all, which the 0D model's f_imp spread may only stand in for.

**Not run:** the full 1D stage joint. Its failure term cannot be met with physical constants; with them its optimum
sits at an unphysical f_imp. `gm/fitted_1d.json` keeps the round 4 values, and the Monte Carlo and failure predictions
stay 0D. 22 tests pass; `gm/fitted.json` unchanged.

**What would decide it.** A start-up model for the first 1–3 ms: a volume burn-through phase before the 1D profiles
take over, or neutral penetration and the ionization front. Or a measurement that separates core Z_eff from edge
radiation. Conductor has no bolometer, so the candidates are the mini spectrometers' C/O line timing in failed vs
successful repeats, which is qualitative only.

### Round 4c–4d (2026-12-01): start-up phase, research, and the first physics corrections

**Start-up phase (`Te_switch`, 30 eV).** From the avalanche until the central T_e passes `Te_switch`, `Plasma1D` runs
the 0D volume-averaged burn-through. It then hands over to the profiles: T(r) of the 0D shape with the 0D stored
energy, and I(r) relaxed to uniform E (`_handover`; new test). Before the start-up refit, χ0 was normalised with the
flat-χ mode rate 5.78/a², and C_tau ran up to 20. χ0 is now normalised with the exact slowest-mode rate of the actual
χ(r) and n_e(r) shapes (`_slowest_mode_rate`): 24.7/a² at `chi_shape` 8.

Refitted on Ip and U_loop: C_tau 2.4, f_imp 0.053, chi_shape 7.3. Repeat-set failures then fall to 2 %. The 1D
joint fit (Lz_peak, f_imp_sigma, hazard_base) brings them back to 15 % (measured 21 %), with f_imp_sigma 2.0 and
Lz_peak 3.4e-31 (J 143 → 129).

**Bug fixed in stage joint** (pre-existing, affects the 0D round-3b fit too). The failure-term cache key rounded
Lz_peak to 8 decimals, which maps every Lz_peak (about 1e-31) to 0. So Lz_peak moves reused a stale failure term. The
key now uses relative precision. The 0D joint fit behind `gm/fitted.json` was not rerun.

**Research** (`docs/research/`, index in its README): four surveys; three verification notes with every equation read
from page images of the papers in `docs/research/pdfs/`; failure statistics from the shot index; a synthesis
(`design-takeaways.md`). The findings that change the model:
- **GOLEM's failures are late collapses.** 22 of the 27 cached short shots with a plasma reach 1.0–2.8 kA and
  collapse after 4–8 ms, with U_loop spiking to 13–24 V. Both models instead fail 0.4–0.8 ms after breakdown at
  0.25 kA. Half of the first shots of a Session fail; the rate falls to 15–20 % after 5–10 shots, and failures persist
  from shot to shot. The proposed failure model is a wall impurity source that discharges clean off. It is not yet
  built.
- **The open-field-line phase is short on GOLEM.** Stray field about 0.2 mT, closed surfaces at 30–100 A,
  L ≈ 50–70 m from the Paschen minimum, consistent with L_c = 60 m. It does not change burn-through.
- **Circuit.** `circuit.py`'s d(L_p I_p)/dt counts ½ I_p dL_i/dt twice (Romero 2010, eq. 23). The model's U_loop
  is the core's dφ/dt, while the pickup measures U_a + μ0R0 ln(b/a) dIp/dt.
- **Radiation.** Non-coronal C and O L_z stays at most about 1.4e-31 W m³. Hydrogen costs 50–76 eV per ionization at
  3–5 eV. The edge T_e measured by probes is 8 ± 3 eV.

**Round 4d, in the 1D overlay only** (`values_1d`; 0D unchanged, the nominal run is identical, 23 tests pass):
- `coupling_consistent`: the circuit gets R_p − ½ dL_i/dt;
- `loop_pickup`, with `b_loop` 0.10 m assumed: the U_loop trace is the pickup value, and `U_drive` keeps dφ/dt;
- `E_ion_model`: E_ion(T_e) = 24.1 + 225/T_e^1.34 eV;
- stage plasma1d holds T_e(a) at 8 eV.

Refit: C_tau 1.98, q_exp 0.31, f_imp 0.027 (Z_eff 1.69), chi_shape 7.9 (near its bound of 8).
- **Ip/U_loop fit, 10 shots (median):** Ip in the ramp-up 0.28 kA (round 4c 0.37); Ip after it 1.25; U_loop in the
  ramp-up 0.60 V (0.53).
- **Flat top:** T_e0 150–205 eV with ⟨T_e⟩ 38–46 eV, l_i 1.5–1.6, q(0) 0.7–0.9. q(0) below 1 means a sawtooth model is
  missing.

| Held out (Session known, 24 copies) | 0D | 1D round 4 | 1D round 4d |
|---|---|---|---|
| Ip rms median | 1.11 kA | 1.13 | 1.18 |
| U_loop rms median | 2.01 V | 1.85 | 2.13 |
| End − measured | +4.1 ms | +4.2 | +5.9 |
| Model failures (measured 4.7 %) | 14.1 % | 1.6 % | 10.3 % |
| Calibration shots, Ip rms | 1.86 kA | 1.03 | 1.36 |

**Why U_loop got worse.** The pickup correction worsens the U_loop misfit because stage circuit fitted the circuit
constants (N1, R1, L_sigma, the core curve) on dφ/dt against the measured U_loop, with the measured Ip imposed.
Those constants already absorb part of the pickup difference. A consistent fix refits stage circuit with
`loop_pickup` on, and that changes `gm/fitted.json`, so it is the user's call.

**Next** (design-takeaways §6):
- the wall impurity source as the failure model;
- non-coronal L_z;
- the χ normalisation (steady-state/mode ratio 0.72, checked) and shape;
- a sawtooth model (q(0) < 1);
- breakdown convection (Valovič) for the no-breakdown failures below 9 mPa.

Earlier fits are kept in `results/history/`: `fitted_1d_round4.json`, `fitted_1d_round4c_plasma.json`,
`fitted_1d_round4c_joint.json`, `validation_1d_round4.json`, `validation_1d_round4c.json`, `validation_1d_round4d.json`.

## 2026-12-01 (round 5): the wall-state failure model, and the U_loop pickup question

Asked for: (1) the wall-impurity failure model, (2) a refit of stage circuit with the pickup U_loop. `gm/fitted.json`
is unchanged (md5 as before round 4); everything new is in the 1D overlay (`gm/fitted_1d.json`, `values_1d`).

**(2) First, because it decided the rest: GOLEM's U_loop is d(phi)/dt.** With the pickup correction of round 4d
(`loop_pickup` 1, b_loop 0.10 m), stage circuit's misfit at the present constants rises from 0.46 to 1.48 V. The
discriminating test is the fastest Ip fall of each of the 20 circuit shots (`analysis/pick_window.py`):
- there the measured U_loop (2–46 V) equals the replay's d(phi)/dt within 0.1–4 V;
- the correction would subtract 5–31 V at those instants;
- no set of circuit constants can absorb a 20 V transient.

So the signal is the core drive. The circuit was not refitted (`CIRCUIT_PICKUP = 0`, `pickup_correction` kept for
the record), and `loop_pickup` is 0 in the 1D overlay too. This also undoes the round-4d U_loop loss.

The same test shows the 20–45 V spike at the end of failed shots is inductive: the circuit's answer to the falling Ip.
It is not a 3–5× resistance rise, as `design-takeaways.md` §0 read it.

**(1) What the failed shots are** (`docs/research/design-takeaways.md` §0b). The 26 cached short shots split into
three groups:

| Group | Shots | Signature |
|---|---|---|
| Density limit | 9 | n_e climbs to 3–5e18, U_loop to 9–12 V, Ip rolls over at 0.6–2.4 kA, n/n_G 0.34–1.03. All are shots 1–3 of Sessions 4780, 4785, 4806, 4808 |
| Fast quench | 15 | normal density, q(a) 5.6–14, Ip 1.1–2.8 kA, a fall in < 0.3 ms. Session rank 1–20; mechanism not identified |
| Weak drive | 2 | U_cd 273–301 V |

**What was tried and dropped:**
- A wall source tied to the ion outflux (DYON's sputtering, `wall_yield` 0.01–0.3) stalls start-up at 0.1–0.4 kA,
  which GOLEM does not show. It is kept as an option, set to 0.
- With the ADAS non-coronal radiation, impurities cannot collapse a 1–3 kA plasma at the usual ne_lav ≈ 1e18. Even
  at n_Z/n_e ≈ 0.9, P_rad stays ≤ 0.3 P_ohm.

**What the model now has** (1D overlay; 0D unchanged):
- **`lz_model` 1** (`gm/radiation.py`): the non-coronal C/O L_z(T_e, n_e τ) and ⟨Z⟩ of
  `atomic-radiation-data.md` Table 2. n_e τ = n_e·min(t − t_start, τ_Z), with a C:O mix of 1:1 (assumed). This
  replaces the Gaussian Lz_peak (3.4e-31 at 12 eV), which was 2–8× above any C/O value and fell away above 30 eV.
- **`imp_model` 1**: wall-origin impurities n_Zw that come off with the wall gas (`wall_O_ratio` per H atom, as water)
  and leave with τ_Z = 5 ms (assumed). Z_eff is computed locally from ⟨Z⟩.
- **First-shot wall gas** (`calibrate.shot_params`): the Session's inventory × (1 + (`inv_first` − 1) e^{−(k−1)/`inv_kc`}),
  with k the rank in the Session (`session_rank`). Sessions without a stage-density inventory get stage wallgas's log
  factor.

**Stage `wallgas`** (new; 58 shots, the first 4 of every Session with interferometry):
- **Residual:** the measured ne_lav, plus the end time of the density-limit failures. Fast quenches only penalize an
  earlier model end.
- **Method:** a grid search. least_squares from (3, 1, 0.1) ended at cost 670, above the 481 of the model without
  the terms; the end times make the cost step-like.
- **Result:** `inv_first` 1.5, `inv_kc` 0.5, `wall_O_ratio` 0.03; cost 446 → 377. Session factors e^2.0 (4780),
  e^1.0 (4785), e^1.5 (4806).
- **Caveats:**
  - Both shape constants sit at the edge of the grid.
  - A larger first-shot factor kills the first shots that survived at 5–7e18 (#54887, #54967, #54985), so the failures
    come mostly from the Session's own wall gas, not from the shot rank.
  - The model ends 6 of the 9 density-limit shots by the density limit, at 4.9–11.7 ms and 2.0–3.0 kA (measured
    5.9–9.8 ms, 0.6–2.4 kA). Missed: #54829, #54830, #55048. These 9 are in-sample.

**Stage `plasma1d`, refitted** (with the table radiation, pickup off and the wall-gas constants):
- C_tau 1.82, q_exp 0.03, f_imp 0.0137, chi_shape 8.0 (bound).
- Cost 17.2 (round 4d) → 14.5.
- Medians: Ip ramp 0.20 kA, Ip after 0.74 kA, U ramp 0.74 V, U all 0.82 V. The 0D model on the same shots gives
  0.60 kA, 1.40 kA, 0.90 V and 0.84 V (cost 21.9).
- The report's 0D column used to run the 1D overlay with `plasma_model` 0. It is now `calibrate.params_0d()`.

**Retired:** the round-4c 1D joint fit belonged to the old failure mechanism, in which the f_imp spread killed
burn-through. It is kept as `report.joint_round4c_superseded` and not applied. `f_imp_sigma` is set to 0.35 (assumed:
the 0D prior) and `f_imp_sigma_session` to 0.

**Held-out validation** (`validate.py --model 1d --mc 24`, 107 shots):

| | 0D | 1D round 4d | 1D round 5 |
|---|---|---|---|
| Ip rms (median) | 1.11 kA | 1.18 kA | 1.25 kA |
| U_loop rms | 2.01 V | 2.13 V | 1.96 V |
| End time − measured (median) | +4.1 ms | +5.9 ms | +3.2 ms |
| abs end-time error | 4.9 ms | 6.0 ms | 4.3 ms |
| Model failures (measured 4.7 %) | 14.1 % | 10.3 % | 3.2 % |
| Calibration-Session Ip rms | 1.86 kA | 1.36 kA | 0.96 kA |

Those medians overstate the gain. A paired per-shot test on the 102 held-out shots with a plasma
(`analysis/paired.py`: Wilcoxon, plus a bootstrap of the median paired difference) shows:
- **Against 1D round 4** (the start of 2026-12-01): the end time is better, median −0.6 ms per shot (90 % interval
  −0.9 to −0.1), 63 shots better and 26 worse, p = 0.003. Ip is −0.08 kA (interval −0.11 to +0.00, p = 0.62), and
  U_loop is unchanged.
- **Against 0D:** not better. U_loop is worse on 72 of 102 shots, median +0.07 V (interval +0.04 to +0.16); the
  lower mean comes from a few large wins. Ip is +0.04 kA (not significant), and the end time is even.
- **Failure prediction has no skill** on the held-out set. There are only 5 measured failures. The Brier score is
  0.059, against 0.045 for predicting the constant rate of 4.7 %; 0D scores 0.066 and 1D round 4 0.047.

**Tests:** 25 pass, including two new ones: the L_z table reproduces the ADAS rows, and the wall gas brings
`wall_O_ratio` × its hydrogen as impurities.

**Not done:**
- **The fast quench** (15 of 26 failures): no wall signature, and neither q(a) nor low density explains it. It needs a
  mechanism (MHD during the ramp? position?) before it can be modelled; until then hazard_base stands for it.
- **The 1D joint (scatter) fit** with the new failure model.
- **The stage-density Session inventories** come from the 0D model. Refitting them in 1D with the first-shot factor is
  the consistent next step.
- **Non-coronal radiation in 0D:** 0D keeps the Gaussian.
- **The 0D joint fit** affected by the round-4c cache-key bug is still not rerun.

## 2026-12-01: why 1D round 5 loses to 0D on held-out shots (design-takeaways §6 step 2)

Analysis only: no model code or constants changed (`gm/fitted.json`, `gm/fitted_1d.json` untouched), nothing touched
the machine. New script `analysis/paired_phase.py` reruns both models nominally on the 102 held-out shots of
`paired.py` (it reproduces the stored `validate.py` Ip and U_loop rms to 0.0005) and splits each shot's window by phase
of the measured Ip: start (first 3 ms), ramp (to 90 % of the peak), flat (above 90 %), decay (to 1 ms before the end).
Output: `results/paired_phase.json`.

**The U_loop loss is the first 3 ms.** Paired 1D − 0D, per phase (median; share of shots where 1D is worse):

| phase (median length) | U_loop rms | Ip rms | U_loop bias 0D / 1D | Ip bias 0D / 1D |
|---|---|---|---|---|
| start (3 ms) | +0.66 V (94/102, p < 0.001) | +0.14 kA (95/102) | −0.34 / −0.86 V | +0.13 / +0.32 kA |
| ramp (14 ms) | +0.13 V (67/96, p 0.007) | +0.14 kA (71/96) | +0.13 / +0.11 V | +0.00 / +0.24 kA |
| flat (11 ms) | +0.01 V (52/102, p 0.91) | +0.01 kA (51/102) | even | even |
| decay (3 ms) | −0.03 V (30/73) | +0.03 kA (37/73) | −1.81 / −1.17 V | even |

Replacing only 1D's start phase with 0D's numbers takes the whole-window result from "worse on 72/102, p 0.011" to
57/102, p 0.21; start and ramp together to 52/102, p 0.59. The flat top and the decay are even. The larger sums of
squares in the flat phase come from a few shots with big errors and do not move the per-shot count.

**What 1D does differently in those 3 ms.** 1D runs the 0D burn-through until the central T_e reaches `Te_switch`
(30 eV, about 5 ms after the start), but with the 1D constants. Medians over the held-out shots:
- l_i is fixed at `li_startup` = 1.30, where 0D starts at 5.9 (fitted `li0`, relaxing over 17 ms). The plasma
  inductance is therefore about half of 0D's.
- The resistance is 0.42× 0D's at 0.25–0.5 ms and 0.63× at 1 ms: f_imp 0.014 against 0.215 gives Z_eff ≈ 1, and
  radiation is ≈ 0 (Prad/Pohm 0.00 against 0.15–0.25).
- The result: Ip rises too fast (+0.43/+0.55/+0.37 kA at 0.25/0.5/1 ms against 0D's +0.29/+0.31/+0.11) and U_loop
  sits too low (−4.0/−3.3/−1.1 V against −2.5/−1.8/0.0). 1D is the worse of the two on 75–98 % of the shots up to 1.5 ms.
- In the ramp (4–16 ms) 1D's Ip stays 0.2–0.4 kA high per shot, where 0D's bias is under 0.1 kA.

**Two quick swaps** (scratch tests, not kept):
- 0D's l_i during the 1D start-up improves the start a little (U_loop +0.66 → +0.51 V, Ip +0.14 → +0.07 kA) but makes
  the ramp much worse (+0.13 → +0.57 V), because l_i then drops from about 5 to 1.3 at the handover.
- 0D's Z_eff in the start-up resistance stops burn-through on most copies (Ip rms 6.9 kA).
So a fix is not to graft either onto the start-up. The start-up and the handover need a peaked early current channel
that 1D carries on with (an l_i that falls by diffusion, not a jump to the relaxed profile), and a start-up resistance
that is not tied to the flat-top f_imp.

**Ip: two Sessions, and the Session factors 1D borrows.** By group, the Ip loss sits in Session 4774 (16 shots,
U_bt ≈ 1100 V, Ip ≈ 10.5 kA: 1D +1.1 kA, worse on 11/16, Ip high in flat top and decay) and Session 4794 (9
`real_time_pid` 1.0.0 shots: 1D Ip 1–3 kA low in ramp and flat top, U_loop +1.6–1.8 V high). The other 77 shots are
even apart from the ramp bias. 1D uses the Session confinement factors that stage plasma fitted for 0D
(`log_C_tau_by_session`; 4794's is −0.38), although 1D's τ_E has q_exp 0.03 against 0D's 2.07. Without those factors:
1D's Ip gets worse overall (+0.31 kA, worse on 62/102) but Session 4794 improves (1.60 → 1.18 kA), and 1D is then
clearly worse than 0D in Ip (+0.13 kA, 76/102, p < 0.001). So the factors are worth having in 1D, but they should be
fitted in 1D.

**What follows for the order of work.**
- Step 1 (refit the Session wall inventories in 1D) should also refit the Session confinement factors in 1D.
- The start-up and handover is where the U_loop is lost. It should get its own item before the scatter fit:
  - an early l_i that falls continuously through the handover;
  - a start-up resistance checked against the first 2 ms of U_loop on the held-out shots.

## 2026-12-01: step 2b (electron-neutral start-up resistance) and step 1 (Session values in 1D)

Nothing touched the machine. `gm/fitted.json` is unchanged (md5 `00f0e242…`); all changes are in the 1D overlay
(`gm/fitted_1d.json`, `values_1d`). 25 tests pass. Earlier overlays: `results/history/fitted_1d_r5_before_2b.json`,
`fitted_1d_2b.json`, `fitted_1d_session1d.json`, `fitted_1d_wallgas_kc2.json`, `fitted_1d_session1d_2.json`. Validation
runs: `results/history/validation_1d_round5.json`, `validation_1d_2b.json`, `validation_1d_step1.json` (= the current
`results/validation_1d.json`); phase breakdowns `results/paired_phase_2b.json`, `results/paired_phase_step1.json`.

### Step 2b: what the first millisecond needed

At 0.1 ms resolution (102 held-out shots, medians), the measured Ip stays near 0 for 0.5 ms after the detected
start (−0.01, +0.04 kA at 0.25, 0.5 ms) while U_loop climbs to 9.2 V. Both models jumped to 0.3–0.6 kA by 0.5 ms. In
those first 0.5 ms the model's n_e is 0.03–0.7e18 against an ionizable fill of a few 1e18: a weakly ionized gas.
Spitzer resistivity does not depend on density, so the model let it carry current as a fully ionized plasma would.
After 1.5 ms both models track the measurement. 1D's fixed start-up l_i (1.30 against 0D's fitted 5.9) is not the
main cause: grafting 0D's l_i onto the start-up only moved the loss to the ramp (README "why 1D round 5 loses").

**Change** (`gm/plasma.py`, `gm/params.py`): `en_model` 1 adds electron-neutral collisions to the resistance of the
0D core, which is also the 1D start-up until `Te_switch`:

R = R_Spitzer (1 + η_en / η_Sp),  η_en = m_e n0 σ_en v_e / (n_e e²),  v_e = √(8 e T_e / π m_e),  η_Sp = Z_eff / (1544 T_e^1.5).

The ohmic power uses the same R. The term scales as (n0/n_e) T_e², so it fades as the gas ionizes; it is negligible
at the 30 eV handover, and the 1D profiles keep Spitzer. It is on in the 1D overlay only (`values_1d`); 0D keeps
`en_model` 0. σ_en joins stage plasma1d (`PLASMA1D_NAMES`, log, bounds 1e-21 to 3e-19 m²). It fits **9.5e-20 m²**
(1.29e-19 after step 1), the size of hydrogen's electron momentum-transfer cross-section at a few eV. TM-1-MH's
1e-20 (`verified-startup-small.md`) is 10× lower. Fixing σ_en without the refit fixed the start but left Ip low
later, so it has to be fitted together with C_tau and f_imp.

Held-out (102 shots, paired per shot, `analysis/paired_phase.py`):

| | 1D round 5 | 1D 2b |
|---|---|---|
| first 3 ms, U_loop rms vs 0D | +0.66 V, 1D worse on 94 | −0.31 V, worse on 28 |
| whole window, 1D U_loop worse than 0D | 72/102 (p 0.011) | 44/102 (p 0.51, even) |
| Ip rms / U_loop rms median | 1.25 kA / 1.96 V | 1.20 kA / 1.87 V |
| 2b against round 5, per shot | — | Ip better on 68/100 (p < 0.001), U_loop on 85/102 (p < 0.001) |
| model failures (measured 4.7 %) | 3.2 % | 2.2 % |

The ramp (3–17 ms) is still +0.16 V worse than 0D on 69/96 shots. Burn-through gets a little easier, since the extra
early resistance also heats.

### Step 1: the Session values in 1D (stage `session1d`, new)

Until now 1D used the 0D Session wall inventories (stage density) and confinement factors (stage plasma), although
its τ_E has a different q dependence (q_exp 0.1–0.2 against 0D's 0.28). New stage `session1d`
(`GM_PLASMA_MODEL=1 python calibrate.py session1d`, 19 min) fits each Session alone. It alternates two rounds of:
- its wall inventory against the interferometry of its density shots (stage density's residual and prior);
- its log C_tau factor against Ip and U_loop of its `plasma_fit_shots` (stage plasma's residual and prior).

The first-shot factor is applied throughout. `_session_report` reads the results (report `session1d`) in 1D mode.

The run order was:
1. session1d with the round-5 first-shot constants;
2. stage wallgas on an extended grid: `inv_first` 1–3 with 1.25, `inv_kc` 0.25–2, `wall_O_ratio` 0–0.1 with 0.015;
3. session1d again with wallgas's result;
4. plasma1d.

**Results:**
- **Stage wallgas:** `inv_first` 2.0, `inv_kc` 2.0, `wall_O_ratio` 0.015, cost 372.9. The round-5 point (1.5, 0.5,
  0.03) costs 447.7, and without the terms 507.8. A probe outside the grid puts `inv_kc` 2 at a minimum: cost 385.7
  at 1, 389.8 at 4, 410 at 8. Session 4780's wall-gas factor is still on its grid edge (log 2.0). The model ends the
  same 6 of 9 density-limit shots as in round 5.
- **Stage session1d:** costs fall from the 0D Session values: interferometry 3780 → 3511, Ip/U_loop 101.8 → 94.2.
  - Inventories come out 10–25 % below 0D's, since the first shots now carry 2× the wall gas: 4812 12.6 → 10.5,
    4790 54.6 → 35.4, 4787 31.6 → 18.9.
  - The confinement factors of the 0D outliers shrink toward 0: 4790 −0.34 → −0.01, 4794 −0.38 → −0.21, 4815
    −0.13 → +0.06.
- **Stage plasma1d:** C_tau 1.79, q_exp 0.23, f_imp 0.0127, σ_en 1.29e-19 m². **chi_shape comes off the bound of 8
  it had sat on since round 4: 4.95.**

Held-out (`validate.py --model 1d --mc 24`; paired on 102 shots):

| | 0D | 1D round 5 | 1D 2b | 1D step 1 |
|---|---|---|---|---|
| Ip rms (median) | 1.11 kA | 1.25 | 1.20 | **0.95** |
| U_loop rms (median) | 2.01 V | 1.96 | 1.87 | 1.85 |
| abs end-time error (median) | 4.6 ms | 4.3 | 4.2 | 4.3 |
| model failures (measured 4.7 %) | 14.1 % | 3.2 % | 2.2 % | 2.7 % |
| failure Brier (constant rate 0.0445) | 0.066 | 0.059 | 0.058 | 0.058 |

**The lower Ip median is not a per-shot gain.** Paired against 2b, step 1 is even: Ip better on 52, worse on 49
(p 0.50); U_loop 45/55 (p 0.42). Against 0D, 1D is now even in Ip (50/51), U_loop (51/50) and end time (46/47).
Against round 5, Ip is no longer significantly better (53/48, p 0.73), where 2b alone was (68/32). U_loop is
67/35 (p 0.08).

By phase against 0D:
- the start improved further (1D worse on 17/102);
- the ramp is unchanged (+0.16 V, 70/96);
- the flat-top Ip runs high (bias +0.27 kA, 0D +0.08).

Session 4794 (the nine 1.0.0 PID shots) went from 0.93 kA worse than 0D to even. Session 4774 (high field, 10.5 kA)
is still 1.3 kA worse.

**Not converged.** Stage wallgas fitted 2.0/2.0 on the first session1d pass, whose inventories have since fallen
10–25 %, and plasma1d moved σ_en, chi_shape and q_exp after the second pass. One more round (wallgas, session1d,
plasma1d: about 35 min) would show whether the loop settles. Failure prediction still has no skill: the Brier score
is above that of a constant rate.

## 2026-12-02: the 1D ramp and the refit loop, stopped (Agent B, finished by hand)

Agent B worked on tasks #4 (the 1D ramp U_loop excess and the flat-top Ip bias) and #5 (converge the 1D refit loop on the
final 0D constants, `gm/fitted.json` md5 9fe9296b…). It was stopped during the third pass of the loop, before its own
write-up. This section is what its files show.

**What it tried.** `chi_norm` 1 (`gm/plasma1d.py`, `gm/params.py`): χ0 set every circuit step so that the steady state of
conduction holds W = τ_E (P_ohm − P_rad), as the 0D start-up core does. With the slowest-mode normalisation the profiles
held ~1.4× the core's W/P, so ⟨T⟩ jumped at the handover (design-takeaways §5). It then ran wallgas → session1d →
plasma1d with it twice (`results/history/fitted_1d_final_loop{1,2}_*.json`), and a control loop with `chi_norm` 0
(`fitted_1d_control_*.json`, not finished). It also added `GM_FITTED` / `GM_FITTED_1D` (pin the constants a run reads)
and the `wall_O_ratio` grid points 0.15 and 0.2.

**The loop did not converge.**

| pass | C_tau | q_exp | chi_shape | σ_en (m²) | inv_kc | wall_O_ratio | plasma1d cost | wallgas cost |
|---|---|---|---|---|---|---|---|---|
| start (ramp refit) | 2.45 | 0.20 | 6.67 | 1.61e-19 | 2.0 | 0.015 | 15.64 | 372.9 |
| 1 | 2.58 | 0.15 | 6.68 | 1.40e-19 | 2.0 | 0.10 | 14.54 | 351.4 |
| 2 | 2.73 | 0.14 | 7.07 | 2.82e-19 | 1.0 | 0.15 (grid edge) | 14.01 | 348.5 |

**Held out it is worse.** `analysis/paired_phase.py`, 102 held-out shots, nominal runs, the final 0D constants
(`results/paired_phase_loop2.json` against `results/paired_phase_step1_final0d.json`):

| 1D constants | median Ip rms | median U_loop rms | ramp U bias | flat-top Ip bias |
|---|---|---|---|---|
| step 1, `chi_norm` 0 | 0.915 kA | 1.80 V | +0.03 V | +0.27 kA |
| loop pass 2, `chi_norm` 1 | 1.016 kA | 1.94 V | −0.30 V | +0.41 kA |

Per shot, pass 2 against step 1: Ip better on 29, worse on 72 (Wilcoxon p 3e-5); U_loop 39/63 (p 0.02). Against 0D
(0.893 kA, 1.49 V): Ip 40/61 (p 0.001), U_loop 51/51.

**Kept.** `gm/fitted_1d.json` is back to the step-1 constants with `chi_norm` 0
(`results/history/fitted_1d_step1_overlay_chinorm0.json`), and `values_1d()` now defaults to `chi_norm` 0. The stopped
pass-3 state is in `results/history/fitted_1d_loop3_stopped_midway.json`. On the final 0D constants step 1 is even with
0D in U_loop (57/45, p 0.79) and slightly behind in Ip (41/60, p 0.004). Its wall-gas values (`inv_first` 2.0,
`inv_kc` 2.0, `wall_O_ratio` 0.015) were fitted on the earlier 0D constants. #4 and #5 stay open.

**Checked after the revert.** `test_model.py` 25/25. `analysis/paired_phase.py --out paired_phase_final.json` on the
restored files reproduces `paired_phase_step1_final0d.json` shot for shot (0D and 1D, all 102 shots, difference 0).
