# What the research says about the GOLEM model design (synthesis, revised 2026-12-01; §0b added in round 5)

> **2026-12-02: the 1D plasma is legacy** (`golem_model/legacy/model_1d/`); the model is developed as 0D only. The
> measured findings here (§0, §0b) still hold for 0D; the 1D design and the §6 steps are kept for reference.

A synthesis of the notes in this folder. The `verified-*.md` notes read every equation from rendered page images of
the PDFs in `pdfs/`, and where they disagree with the first-round notes they take precedence. "Checked here" means
re-derived or computed in this session.

## 0. The main finding: GOLEM's failures are late collapses, not failed burn-through (checked here)

**Measured.** Of the cached Conductor shots that end within 10 ms of breakdown, 27 formed a plasma. 22 of them
reached I_p 1.0–2.8 kA and ended 3.7–9.8 ms after breakdown. In the last 0.3 ms U_loop rose to 13–24 V, which means
the resistance rose 3–5× and T_e fell about 2–3×. Only 5 stayed below 1 kA.
Shot list: `golem-failure-statistics.md`; data: `data/*.npz`.

**Model.** The failed copies of the 0D and 1D models (repeat set, 240 copies each) collapse 0.4–0.8 ms after
breakdown at I_p ≈ 0.25 kA. That is the classic burn-through failure GOLEM rarely shows.

**What this suggests.** GOLEM shots do burn through. A few milliseconds later, during the current rise, their
temperature collapses. The literature points to a growing impurity content:
- DYON's wall source tied to the ion outflux, through sputtering and O release (`verified-dyon.md` §4);
- the clean/dirty-wall contrast on GOLEM: T_e 58 against 26 eV, U_loop 4.3 against 7.0 V, same breakdown voltage
  (Svoboda 2019, `verified-startup-small.md` §4.3);
- the shot index: half of the first shots of a Session fail, the rate falls to 15–20 % after 5–10 shots, and failures
  persist from shot to shot (`golem-failure-statistics.md`).

So the failure parameter is a **wall-state impurity yield** that discharges clean off. The lognormal f_imp spread
cannot reproduce this; it gives early failures or none. The open-field-line loss does not matter on GOLEM (§1).

## 0b. Round 5 revision (checked here, 2026-12-01): three kinds of short shot, and the U_loop spike is inductive

Measured Ip, U_loop and ne_lav of the 26 cached short shots (`analysis/fail_density.py`, `quench_q.py`, `lowdens.py`; traces in `results/history/fail_traces.png`):

| Group | Shots | What happens | Wall signature |
|---|---|---|---|
| Density limit | 9 (Sessions 4780, 4785, 4806, 4808) | ne_lav climbs to 3-5e18, U_loop rises to 9-12 V, Ip rolls over at 0.6-2.4 kA; n/n_G 0.34-1.03 at the Ip peak (long shots: 0.06) | every one is shot 1-3 of its Session |
| Fast quench | 15 | Ip ramps to 1.1-2.8 kA at normal density (n/n_G 0.02-0.18), U_loop 3.5-6.8 V, q(a) 5.6-14, then falls in < 0.3 ms | none: Session rank 1-20 |
| Weak drive | 2 | U_cd 273-301 V, Ip < 0.5 kA | — |

- **The 20-45 V U_loop spike at the end is inductive.** It is the circuit's answer to the falling Ip. In the
  replay with the measured Ip imposed (stage circuit), d(phi)/dt reproduces the measured U_loop within 0.1-4 V
  during the fastest Ip fall of each of the 20 circuit shots. So §0's reading "the resistance rose 3-5x" is wrong.
- **The pickup correction of §2.2 does not apply to GOLEM.** At those instants it would be −5 to −31 V. The measured
  U_loop is the core drive d(phi)/dt (`loop_pickup` stays 0; README round 5).
- **The first shots of a Session carry more gas** even when they survive: #54887 4.0e18, then 2.5, 1.9, 1.6e18;
  #54967 4.7e18, then 3.0, 2.0. That is the wall gas the particle balance's `wall_inventory` already describes.
- **Impurity radiation alone cannot collapse a 1-3 kA plasma at normal density.** With the non-coronal C/O table
  (0.3-1.6e-31 W m^3) and n_Z/n_e up to 0.9, P_rad stays ≤ 0.3 P_ohm at ne_lav ≈ 1e18 in the 1D model. At 3-10e18
  it reaches P_ohm. A wall source tied to the ion outflux (DYON) instead stalls start-up at 0.1-0.4 kA, which GOLEM
  does not show.

So the wall-state failure is the **density limit of the first shots**: wall gas (and the O it brings, as water)
raises n_e and the radiation until the plasma collapses. The fast quench has no wall signature and no identified
cause (not q(a), not low density); it stays a random hazard. See README round 5.

## 1. Breakdown and the open-field-line phase on GOLEM: short

GOLEM-specific numbers (`verified-startup-small.md`): the stray field B⊥ ≈ 0.1–0.2 mT; closed flux surfaces at I_p ≈
30–100 A (I_crit ≈ 425 A × B⊥[mT]); B_t at breakdown only 0.05–0.15 T; avalanche duration 1–2.5 ms. The measured
Paschen minimum (10–14 mPa) implies L ≈ 50–70 m, which agrees with the model's L_c = 60 m.

**Rough check, done here.** During the open phase τ_∥ = L/C_s ≈ 42 m / 3×10⁴ m/s ≈ 1.4 ms, at 5 eV, B_t 0.1 T and
B⊥ 0.2 mT. That is longer than the model's start-up τ_E (≈ 10–80 µs), and the phase ends within about 0.1 ms anyway.
So the DYON-style open-field-line loss does not change burn-through on GOLEM. The first-round note's I_ref of 0.4–2 kA
and B⊥ of 1–5 mT were wrong.

**What matters for breakdown** (not burn-through): Valovič's convective E×B loss τ_conv ≈ 2aB⊥/E. It scales as 1/p and
is the most likely cause of the no-breakdown failures below 9 mPa that the avalanche model misses. Also the
runaway-regime drift speed, and the curvature drift at low B_t. Breakdown does not depend on the wall state.

## 2. Circuit coupling (verified: Romero 2010, Felici 2012)

1. **The ½ I_p dL_i/dt overcount is real.** With R_p = P_ohm/I_p², the plasma branch is
   R_p I_p + (L_e + L_i) dI_p/dt + ½ I_p dL_i/dt; `gm/circuit.py` uses d(L_p I_p)/dt. Fix: pass the circuit
   R_p − ½ dL_i/dt. Better, follow ASTRA option 3, equivalent to Felici's Robin condition:
   L_e dI_p/dt + U_a = V_OH, with U_a from the 1D solve.
2. **The model's U_loop is not what the pickup loop measures.** `circuit.py` reports dφ/dt of the core, which is the
   drive V_OH = U_a + L_e dI_p/dt. A loop outside the plasma measures about U_a + μ0R0 ln(b/a) dI_p/dt. The difference
   is μ0R0(ln(8R0/b) − 2) dI_p/dt ≈ 0.74 µH × dI_p/dt for b = 0.10 m. That is 0.3–0.7 V during the current rise, the
   same size as the model's ramp-up U_loop misfit. It is checked here; b_loop is not documented (KB: assumed about
   0.10 m).
   Stage circuit fitted the circuit constants on dφ/dt against the measured U_loop, with the measured I_p imposed, so
   part of this may already be absorbed there.

## 3. Radiation and ionization (verified: Carolan 1983 against ADAS)

- Non-coronal C and O L_z: at most about 1.4×10⁻³¹ W m³ (Carolan and ADAS agree within about 30 % above 10 eV). For
  the carbon values at 5 eV and 10 eV, see `verified-coupling-radiation.md` §5.2. The fitted Gaussian peak of
  3×10⁻³¹ is above any C or O value, so it needs metals or a higher f.
- Mean charge of C is about 2–4, not 6. Z_eff from ⟨Z⟩.
- Hydrogen energy cost per ionization: E_ion ≈ 24.1 + 225/T_e^1.34 eV (fitted to ADAS in `atomic-radiation-data.md`):
  76 eV at 3 eV, 50 eV at 5 eV, 30 eV only above about 15 eV.
- H₂ dissociates within about 0.1 ms at 6 eV (TM-1-MH).

## 4. Priors (measured, GOLEM unless noted)

| Quantity | Prior | Source |
|---|---|---|
| Edge T_e at the limiter | 8 ± 3 eV (H₂) | ball-pen probe, Dimitrova 2024 |
| Plasma radius | LCFS 45–80 mm, often inside the 85 mm limiter | Nanobashvili 2025, Macha 2023 |
| T_e0 in the flat top | Spitzer 40–65 eV with a clean wall, 25–40 eV with a dirty one (2016–2019 era) | Svoboda 2019 Fig. 11 |
| Z_eff | 1.5–4 | small-tokamaks.md |
| l_i | 0.3–1.8 physical; above about 3 means a circuit gap | — |
| Vessel | R_v ≈ 10 mΩ, τ_v ≈ 0.11 ms (Sarancha), not 15 ms (unverified figure in small-tokamaks.md) | verified-startup-small.md |
| Avalanche duration | 1–2.5 ms; breakdown E 2.5–4.5 V/m | Svoboda 2019, Sarancha 2021 |
| Spitzer T_e in the first ~1 ms | biased by runaways (×3–4 at TM-1-MH) | Raicu 1987 |

## 5. Transport in 1D

**χ normalisation (checked here).** With uniform heating the steady state gives W/P = a²/(8χ); the slowest mode decays
in a²/(5.78χ), a ratio of 0.72. Fix this, or normalise on the running W/P.
**Done (2026-12-01, Agent B, `chi_norm` 1 in the 1D overlay):** χ0 is now set every circuit step so that the steady
state of conduction with the present ohmic heating profile holds W = τ_E (P_ohm − P_rad), edge part included, which is
what the 0D start-up core does with the same τ_E. With the slowest-mode normalisation and central ohmic heating the
profiles held about 1.4× the 0D core's W/P, so ⟨T⟩ jumped by ~35 % within 0.5 ms of the handover and R_p fell by 40 %:
U_loop was 0.4 V high just before the handover and 0.3–0.45 V low for 5 ms after it (README "2026-12-01/02").
**Then switched off again (2026-12-02):** refitted with it (two passes of wallgas → session1d → plasma1d on the final 0D
constants), held-out Ip got worse than with the step-1 constants (29 of 102 shots better, 72 worse, p 3e-5), the ramp
U_loop bias overshot (+0.03 → −0.30 V) and the flat-top Ip bias grew (+0.27 → +0.41 kA). The code stays, `chi_norm` 0
(README "the 1D ramp and the refit loop, stopped").

**Other changes:**
- a physics shape for χ instead of a free `chi_shape` (χ ∝ q²);
- the Sauter or Redl neoclassical η (+5–30 %);
- T_e(a) about 8 eV.

## 6. Order of work (revised after round 5, 2026-12-01)

**Done.** The status as of round 5 is in README "round 5".
- Coupling fix: kept.
- Synthetic pickup U_loop: rejected by the data, §0b.
- T_e(a) = 8 eV and E_ion(T_e).
- Non-coronal L_z and ⟨Z⟩ for C and O: 1D only.
- Wall-state failures through the first-shot wall gas, stage `wallgas`. The outflux wall source was tried and dropped.

**Where things stand.** In a paired per-shot test on the held-out shots, the 1D model of round 5 is not better than
0D in Ip or U_loop. It beats the morning's 1D only in end times, and its failure prediction has no skill
(README round 5).

**Next, in order:**
1. **Done, first round (2026-12-01, stage `session1d`; README "step 2b … and step 1").** Session inventories and
   confinement factors are now fitted in 1D; `inv_first` 2.0, `inv_kc` 2.0, `wall_O_ratio` 0.015 (inside the grid).
   Held out it is even with 2b per shot; the loop (wallgas, session1d, plasma1d) is not yet converged. Original text:
   **Refit the Session wall inventories in 1D.** Fit stage density's per-Session `wall_inventory` with the 1D plasma
   and the first-shot factor, jointly with `inv_first`, `inv_kc` and `wall_O_ratio`. They now come from the 0D model,
   and `inv_first` and `inv_kc` sit at the edge of the grid. Extend the grid below 1.5 and 0.5. Refit the Session
   confinement factors (`log_C_tau_by_session`) in 1D in the same pass: 1D now borrows 0D's (step 2).
2. **Done (2026-12-01, `analysis/paired_phase.py`, README "why 1D round 5 loses to 0D").** The U_loop loss is the
   first 3 ms. With 0D's numbers there, 1D is even with 0D (57/102 worse, p 0.21). 1D's start-up runs with l_i 1.30
   (0D: 5.9) and Z_eff ≈ 1, so Ip rises too fast and U_loop is 1–4 V low. Flat top and decay are even. The Ip loss sits
   in Sessions 4774 and 4794, and in a +0.2–0.4 kA ramp bias. **New step 2b, the start-up and handover:** an early l_i
   that falls continuously through the handover (grafting 0D's l_i onto the start-up only moves the loss to the
   ramp), and a start-up resistance checked against the first 2 ms of U_loop.
   **2b done (2026-12-01):** the first millisecond needed electron-neutral resistivity, not l_i (`en_model`, σ_en
   fitted 0.95–1.3e-19 m²). 1D now beats 0D in the first 3 ms and is even overall. Left: the ramp (+0.16 V against
   0D, 3–17 ms) and the flat-top Ip bias (+0.27 kA after step 1).
   **Tried and reverted (2026-12-02):** `chi_norm` 1 with a refit loop did not fix these and made held-out Ip worse
   (§5). The loop did not converge either: σ_en went 1.4 → 2.8e-19 m² between passes and `wall_O_ratio` moved to the
   new grid edge (0.15). Still open, with the step-1 constants in `gm/fitted_1d.json`.
3. **The fast quench** (15 of 26 short shots: normal density, q(a) 5.6–14, a fall in < 0.3 ms). Look for a mechanism
   before modelling it:
   - position: radial and vertical field at the quench, the stabilized against the unstabilized shots;
   - the current-ramp rate and a hollow current profile in 1D (q_min off axis);
   - runaway signatures (HXR, if recorded).
   Until then `hazard_base` stands for it.
4. **The 1D joint (scatter) fit** with the new failure model: `f_imp_sigma` is now an assumed 0.35, and Session
   factors on the wall gas would replace the f_imp factors. Check failure skill with the Brier score against a
   constant rate, not with the failure fraction.
5. **χ normalisation (0.72) and a physics shape for χ;** neoclassical η (§5). A sawtooth model, since q(0) < 1.
6. **Breakdown:** Valovič convection and the runaway-regime avalanche (§1), for the no-breakdown failures below 9 mPa.
7. **0D:** rerun the 0D joint fit (the round-4c cache-key bug), and decide whether 0D gets the L_z table too.
