# Burn-through and start-up models: what the literature says, and what it means for the GOLEM model

Research note, 2026-12-01. Sources: journal papers (open-access versions where they exist), lab preprints, and code that was read directly.
How each equation was obtained is marked: **(rendered)** means read from rendered ar5iv HTML; **(code)** means read from source code; **(from text, verify)** means taken from PDF-to-text output. "My estimate" marks numbers I derived for GOLEM; none of them comes from a paper.

---

## 1. Burn-through models

### 1.1 Code overview

| Code / model | Where it comes from | What is 0D, what is resolved | Impurities | Plasma volume |
|---|---|---|---|---|
| **Lloyd 0D** (the origin of BKD0 and DYON) | Lloyd, Carolan, Warrick, PPCF 38 (1996) 1627; Lloyd et al., NF 31 (1991) 2031, doi:10.1088/0029-5515/31/11/001 | Everything 0D. The electron energy loss uses τE = 5×10⁻²¹ τ0 ne with τ0 ≈ 0.2–2, and τp is a constant of 5–50 ms (from text, verify; as summarised by Kim 2012, [K12]) | Fixed fraction of n_D. D recycling R = 1.01 ([MU13]) | Fixed. Neutral volume V_n ∝ λ_iz |
| **SCENPLINT** (Efremov / ITER; Gribov, Belyakov, Mineev) | Gribov et al., NF 47 (2007) S385, doi:10.1088/0029-5515/47/6/S08; Belyakov et al. 2003 (TRANSMAK) | 0D | Prescribed growth: n_C/n_e = 0.013 + 0.03(1 − exp(−t/0.25 s)) (from text, verify; quoted in [K12]). Uses Zhogolev atomic data, which includes Δn = 0 transitions that ADAS omits ([FEC20]) | Prescribed |
| **BKD0** (ENEA/CNR) | Granucci et al., NF 55 (2015) 093025, doi:10.1088/0029-5515/55/9/093025 | 0D, coupled to the GRAY beam-tracing code for ECH absorption ([IAEA14]) | ADAS | Prescribed. Equations not read (paywalled, and the EPS PDF sits behind bot protection) |
| **DYON** (JET / UKAEA, H.-T. Kim) | [K12] NF 52 (2012) 103016; [K13] NF 53 (2013) 083024 (arXiv:1309.4890); [K13b] PPCF 55 (2013) 124032 (arXiv:1403.0380) | 0D energy and particle balance. Every charge state of D, C, O (Be, N) is evolved with ADAS rates. Two-ring circuit (plasma plus passive structure) | Self-consistent wall sources: recycling and sputtering driven by the ion outflux | Prescribed from EFIT in 2012–13. Neutral penetration volume depends on the species |
| **Electromagnetic DYON** | [K22] NF 62 (2022) 126012, doi:10.1088/1741-4326/ac9194; [K26] NF (2026), doi:10.1088/1741-4326/ae3caa | 0D plasma. Full circuit for coils and vessel elements. 2D vacuum ψ map with field-line tracing | 0.1 % initial O in the prefill, plus C chemical sputtering Y = 0.03 on carbon walls | **Computed**: open field lines that pass the Townsend test, plus the closed-flux-surface region |
| **DYON-RE** | Lee, Kim, de Vries et al., arXiv:2604.27395 (2026) | DYON plus a runaway model with partial parallel confinement on open field lines | as DYON | as DYON |
| **STREAM** (Chalmers) | Hoppe, Ekmark, Berger, Fülöp, J. Plasma Phys. 88 (2022) 905880317, arXiv:2203.09900 [H22] | DYON-like 0D model built inside DREAM, plus runaway electrons. The code also contains an experimental radial-diffusion option (§5) | ADAS, all charge states | a(t) may be prescribed |
| **BBS0D** (Tsinghua, MATLAB) | Li et al., NF 65 (2025) 066017, doi:10.1088/1741-4326/add1f0 [L25] | 0D plasma with 2D Green's-function fields. Plasma region is an ellipse fitted to Townsend-passing open field lines plus the closed region | H, C, N, O charge states. Includes neoclassical resistivity and electron–neutral resistivity | Computed, as in electromagnetic DYON |

I found no published "DYON-1.5D" code, no start-up code called "BURN", and no radially resolved burn-through code with charge-state impurities, despite several searches. The nearest 1D neutral-penetration fluid code is IMAGINE, which models massive gas injection rather than start-up ([eprints.whiterose.ac.uk/129342](https://eprints.whiterose.ac.uk/129342)).

### 1.2 DYON equations (the reference model all codes were benchmarked against)

**Electron energy** [K13] (rendered), with the terms written out in [K12] (from text, verify):

3/2 d(n_e T_e)/dt = P_oh − (P_iz + P_rad) − P_equi − P_conv^e, with P_oh = I_p² R_p / V_p and P_conv^e = 3/2 · n_e T_e / τ_e, where τ_e = τ_D.

- Ionization and radiation from neutrals are weighted by V_n^A / V_p, the fraction of the plasma volume that neutrals reach.
- Ion stages radiate PLT + PRB − ACD·W, i.e. the recombination potential energy is subtracted. All coefficients come from ADAS.

**Ion energy**: 3/2 d(n_i T_i)/dt = P_equi − P_cx − P_conv^i (from text, verify).
- Charge exchange acts only inside the D-neutral volume.
- The cold atoms are at T0 = 0.026 eV.

**Deuterium atoms** [K13 eq. 5.3] (rendered):

dn_D⁰/dt = (1/(γ_n^D V_V)) · [V_p R_rec n_e n_D⁺ − V_n^D R_iz n_e n_D⁰ − V_n^D Σ_I Σ_z R_cx^{z} n_D⁰ n_I^{z+}] + Γ_D,in^total / (γ_n^D V_V)

- The neutral-volume factor is γ_n^A = 1 − (V_p − V_n^A)/V_V (from text, verify). In words: neutrals fill the whole vessel except the part of the plasma they cannot penetrate.
- The recycled influx is Γ_D,in = V_p Y_D^D n_D⁺ / τ_D, plus a gas-puff term.

**Impurities**: one balance equation per charge state, solved as a tridiagonal matrix [K12 eqs. 2.33–2.36] (from text, verify).
- Neutral impurity atoms are ionized only inside V_n^I.
- Charge exchange with D⁰ acts only inside V_n^D.
- Every ionized state is lost at the rate n_I^{z+}/τ_I, with τ_I = τ_D.

**Neutral screening** [K12] (from text, verify; identical in PYDYON code):

V_n^A = 2πR[πκa² − πκ(a − λ_iz)²] if λ_iz ≤ a, otherwise V_n^A = V_p.

- PYDYON computes the mean free path as λ_iz = √(2T_i/m) / (n_e SCD) **(code)**. The neutral speed is therefore taken at the ion temperature.

**Confinement on open field lines** [K12] (from text, verify; confirmed in PYDYON and STREAM code):

- Parallel loss: τ_∥ = L_f / C_s, with C_s = √(e(T_e + T_i)/m_D).
- Connection length: L_f = 0.25 a (B_φ/B_z) exp(I_p/I_ref).
  - B_z = √(B_v² + B_eddy²), where B_eddy = μ0 I_passive / (2π l).
  - I_ref = 100 kA for JET, the current at which closed flux surfaces appear.
- Perpendicular loss: τ_⊥ = a/v_Bohm, with v_Bohm = 2D_Bohm/a and D_Bohm = T_e/(16 B_φ).
  - [K12] multiplies τ_⊥ by an extra factor exp(a/λ_ii); PYDYON leaves it out **(code)**.
- Combined: 1/τ_D = 1/τ_∥ + 1/τ_⊥.

**Recycling and sputtering** [K12, K13] (rendered or from text):

- D recycling: Y_D^D(t) = c1 − c2(1 − e^{−t/c3}).
  - Carbon wall (decays from >1): c1 = 1.1, c2 = 0.09 (paper) or 0.05 (PYDYON), c3 = 0.1 s.
  - Be wall (rises from <1): c1 = 0.9, c2 = −0.1.
- Carbon wall:
  - Chemical sputtering of C by D: Y_D^C = 0.03, a constant justified by lab data at about 500 K. The PYDYON code uses 0.015.
  - O on C releases CO: Y_O^O = Y_O^C = 1.
  - Recycling: O fully recycles (Y_O^O = 1); C does not (Y_C^C = 0).
- Be wall: Bohdansky physical sputtering, Y = Q S_n(ε) g(δ), with impact energy E0 = 2kT_i + 3kT_e [K13] (rendered).

**Initial state after the avalanche** [K12] (from text, verify):
- Ionization degree γ ≈ 0.002, the Papoular criterion for Coulomb collisions starting to dominate.
- T_e = 1 eV, T_i = 0.03 eV.
- Current density j = 382.5 × E [A m⁻²].
- Plasma resistance R_p = 5×10⁻⁵ lnΛ Z_eff · 2R/a² · T_e^{−3/2}; PYDYON fixes lnΛ = 10.

**Analytic radiation barrier** [K13 eqs. 2.8–2.15] (rendered). For pure D in a closed box (Y = 1):
- Neutrals: n_D⁰ = n_D⁰(0) − (V_p/V_V) n_e.
- The loss V_p P_RI n_e n_D⁰ peaks at an ionization degree γ_iz = V_V/(V_V + V_p).
- Peak value (the barrier): P_RIB = V_V P_RI(T_e) n_D⁰(0)²/4.
- The barrier rises as p₀². It depends on the vessel volume, not on the plasma volume.

### 1.3 Plasma volume evolution

- **Prescribed** (2012–13 DYON, SCENPLINT, BKD0): R(t) and a(t) are taken from EFIT. Their value in the burn-through phase is uncertain because EFIT is poor there [K12].
- **Computed** ([K22], [K26], [L25]):
  - An open field line counts as plasma if its mean ⟨E_∥⟩ exceeds the Townsend field, E_T = 93.76 p[Pa] / ln(3.825 p[Pa] L_open) (from text, verify).
  - Closed-flux-surface regions are added as I_p rises.
  - The volume starts filling the vessel (open field lines). It then **shrinks** as closed surfaces take over and the neutrals that sustain the open-field plasma are used up ([K22] Fig. 4; [K26] Fig. 9d).
- The ITPA benchmark found that volume evolution and eddy currents were the main reasons the codes disagreed ([FEC20]).

### 1.4 What decides failure

- **Pure-D view**: the loop voltage cannot overcome the barrier. Prefill pressure sets the upper limit of the operating window, Townsend breakdown sets the lower limit, and burn-through sets the minimum V_loop. All five machines in [K26] show this pattern (Fig. 2).
- **Carbon wall**: the barrier is dominated by C. Its height is linearly correlated with C²⁺ influx (JNM 438 (2013) S1271, arXiv:1306.6857).
- **Be wall**: the barrier is dominated by D unless other impurities are present [K13].
- **Initial low-Z content**:
  - [K26] used 0.1 % O for all machines.
  - Failed shots near the low-V_loop boundary in MAST-U and **VEST** (stainless steel, R/a = 0.3/0.2 m) were predicted correctly only when the initial O was raised to **2 %**.
  - In EAST the operating space shrinks once O exceeds 1 %.
  - ITER fails at 5 % O.
- **Small devices**: SUNIST-2 needed about 9 % C, 6 % N and 6 % O (Z_eff > 2.5) to reproduce I_p with Spitzer resistivity. Adding neoclassical resistivity lowers these fractions [L25].
- **Too small an initial plasma volume** (too few Townsend-passing field lines) also causes failure: resistance stays high, ohmic power stays low, and T_e stays low ([L25]; [K26] citing [K24]).

---

## 2. Is a 0D-then-1D handover used, and with what switch?

I found **no published model that switches from 0D to 1D at a T_e threshold.** What exists:

- **Codes that stop at burn-through and leave the rest to someone else.** DYON runs until burn-through is complete; [K26] notes that continuing into ramp-up needs a prescribed gas-puff waveform. DYON's completion markers are:
  - the D ionization degree approaching 1 (the barrier peak is at γ_iz = V_V/(V_V + V_p));
  - the impurities reaching a high dominant charge state ("O⁵⁺ becomes dominant" marks completion in ITER [K26]; Be⁴⁺ in [K13b]);
  - the experimental definitions: I_p rising by tens of kA counts as success; strong Dα with no I_p rise counts as burn-through failure [K26].
- **1D codes that start after burn-through with imposed profiles.** The JINTRAC-based HFPS starts TCV ramp-up at the first Thomson profile (34 ms), with an imposed current profile and Z_eff = 1.5. It cannot model burn-through because it assumes a fully ionized plasma. The authors say the initial q profile is a large uncertainty (Marin et al., NF 65 (2025) 036015, doi:10.1088/1741-4326/adb169).
- **STREAM's undocumented radial option.** The code holds an electron heat diffusion term with D = (3/2)·a²/τ, built from the 0D confinement time **(code**: `src/Equations/ElectronHeatTransportDiffusion.cpp`, [github.com/chalmersplasmatheory/STREAM](https://github.com/chalmersplasmatheory/STREAM)). It is not described in [H22].
- **Experiments show profiles already exist during burn-through.** At JET, the Spitzer resistance needs volume-average T_e of 10–50 eV while C III line emission says 5 eV. A single temperature cannot describe the plasma: the core is hotter and the line-emitting edge is cold (de Vries et al., NF 53 (2013) 053003; preprint EFDA-JET-PR(12)30 [DV13]).

**Switch criteria that the literature supports** (in place of T_e alone):
- ionization degree past V_V/(V_V + V_p), and in practice > 0.9–0.99;
- dP_rad/dt < 0 with P_oh > P_rad + P_iz (the barrier has been crossed; this is the DYON condition dT_e/dt > 0, P_e > 0 [K13]);
- closed flux surfaces have formed (I_p ≳ I_ref);
- impurities have moved beyond their strongly radiating low charge states.

---

## 3. Why nominally identical shots fail at random

**JET statistics** [DV13] (from text):
- Carbon wall: 8.8 % of discharges failed to break down; the ITER-like wall cut this to 2.7 %.
- More than 85 % of non-sustained breakdowns failed in the **burn-through** phase, not in the avalanche.
- Failures were "mostly" linked to **deconditioning, e.g. after disruptions**.
- Failed shots took on more density than the prefill explains, which points to **wall outgassing and impurity influx**.
- At a later time slice, failed shots form a separate cluster in (n_e, R_p) space, i.e. at a T_e that is too low.
- After nitrogen seeding there was a legacy of about two dozen discharges with raised burn-through radiation. **Failures are therefore correlated in time, not independent from shot to shot.**

**Other causes reported**:
- **Wall state and initial impurity inventory.** Shots near the boundary flip between success and failure when initial O changes from 0.1 % to 2 % [K26]. In C-wall JET, chemical sputtering decides the radiation [DV13, K13].
- **Error and stray fields, connection length, eddy currents.**
  - Stray fields shorten L_f and with it τ_∥.
  - Eddy currents add B_z.
  - In KSTAR, "random start-up failures" disappeared once ferromagnetic distortion of the vertical field (field index n > 3/2, radial instability) was corrected (Mueller, Phys. Plasmas 20 (2013) 058101, [PPPL-4836](https://bp-pub.pppl.gov/pub_report/2013/PPPL-4836.pdf) [MU13]).
  - On GOLEM, avalanche particle losses are attributed to E×B drift from polarisation by B_⊥, giving τ_loss ≈ a B_⊥/E. The B_⊥ sources named are vessel current, **iron-core transformer** stray field, and TF-coil misalignment. With a longer Bt–Et delay, the breakdown voltage "has a much wider spread and has unpredictable values" (Siusko et al., Ukr. J. Phys. 66 (2021) 231, doi:10.15407/ujpe66.3.231 [SI21]).
- **Prefill uncertainty.**
  - GOLEM cannot set exactly the requested pressure [SI21].
  - [K26] needed a per-machine "p0 coefficient" of 0.1–1.35 on the gauge reading.
- **Runaway electrons at low density.** At low prefill, runaways can carry the current and stop ohmic heating [H22, K26]. STREAM proposes E/E_D ≳ 3 % sustained after burn-through as a warning sign [H22].
- **Space charge and E×B in the avalanche** (Yoo et al., Nat. Commun. 9 (2018) 3523) make breakdown predictions for individual shots inexact [K26].

**How others model the scatter.** No paper I found treats failure probability as a Monte-Carlo spread over impurity content.
- [K22] (34 MAST shots) and [K26] are deterministic: each shot is driven by its own control-room inputs (coil currents, p0, puffing).
- In [K26], failures are recovered by raising initial O.
- The statistical evidence ([DV13]) points to slowly varying wall-state variables and to shot history, not to independent random draws.

---

## 4. Impurity radiation in burn-through

- **Coronal shape.** Coronal cooling rates peak at about 8 eV for C and about 20 eV for O. Be radiates about 10× less [MU13].
- **Charge-state-resolved models matter.** DYON, STREAM and BBS0D all evolve every charge state over time (non-equilibrium); none uses coronal L_z.
  - DYON reproduces the rise and fall of the C²⁺ (465 nm) photon emission seen at JET only because the impurity charge states evolve [K12].
  - Atomic data change the answer: SCENPLINT radiates more than ADAS-based codes because it includes Δn = 0 transitions [FEC20].
- **GOLEM is far from coronal equilibrium (my estimate).** n_e ≈ 3×10¹⁸ m⁻³ and an open-field-line τ_p ≈ L_f/C_s ≈ 10 m / 4×10⁴ m s⁻¹ ≈ 0.25 ms give n_e τ ≈ 10¹⁵ m⁻³ s. Even with τ ≈ 1 ms it is about 3×10¹⁵.
  - Light impurities need much larger n_e τ to reach coronal balance. The n_e τ dependence of charge-state balance and radiation for C, O, Fe and Mo is given in Carolan & Piotrowicz, Plasma Phys. 25 (1983) 1065, doi:10.1088/0032-1028/25/10/001 (not read in full).
  - Consequence: low charge states persist above their coronal temperature range, so L_z stays high well above the coronal peak. A fixed Gaussian in ln T_e peaked at 12 eV underestimates radiation from hot plasma that holds freshly released impurities. It also has no memory of how far ionization has progressed.
- **Size of the barrier for GOLEM (my estimate, order of magnitude only).**
  - Geometry: V_V ≈ 2π²(0.4)(0.1)² = 0.079 m³ and V_p ≈ 2π²(0.4)(0.085)² = 0.057 m³. The critical ionization degree is V_V/(V_V + V_p) ≈ 0.58.
  - Hydrogen fill: 10 mPa H₂ gives 4.8×10¹⁸ H atoms m⁻³, about 3.8×10¹⁷ atoms in total. At roughly 30–40 eV per ionization plus dissociation, that is **about 2–3 J**, i.e. about 0.2–0.5 ms of 5–15 kW ohmic power. **The hydrogen barrier alone should rarely cause failure at GOLEM.**
  - Impurities: P_rad = n_e² f L_z V_p. With n_e = 3×10¹⁸ m⁻³ and an assumed non-coronal L_z ~ 10⁻³¹ W m³ (an order-of-magnitude assumption, verify with ADAS), f = 3 % C/O gives about 1.5 kW and f = 10 % gives about 5 kW. This is comparable to P_oh. **The failure threshold is therefore a few % to about 10 % low-Z**, consistent with VEST (2 % O) and SUNIST-2 (C + N + O ≈ 20 %) [K26, L25].
- **Typical start-up impurity content.**
  - DYON ITER and JET inputs: initial n_Be = 1 %, n_C = 0.5 %, n_O = 0.1 % of n_D(0) [K13b].
  - GOLEM/CASTOR quote Z_eff ≈ 2.5 for the main discharge [SI21].
  - TCV ramp-up modelling starts at Z_eff = 1.5 (Marin 2025).

---

## 5. Open-source code

| Repository | Language / licence | What it solves (read from the code) |
|---|---|---|
| [chalmersplasmatheory/STREAM](https://github.com/chalmersplasmatheory/STREAM) (commit 861eef5, 2025) | C++17 (PETSc, GSL, HDF5) plus Python. **No licence file** at the repository root, so reuse terms are unclear. Built on DREAM (MIT) | 0D start-up model: energy and charge-state balance with ADAS, neutral volume V_n(λ), L_f = (k a B)/(4B_z)·exp(I_p/I_ref) (`ConnectionLength.cpp`), plasma–wall circuit, sputtering/recycling matrix Y, ECH optical depth, runaways (Dreicer, avalanche, τ_re that blends parallel and drift losses). Optional radial diffusion terms (§2) |
| **PYDYON** (folder `py/PYDYON` in STREAM) | Pure Python (numpy, scipy `solve_ivp`, h5py; ADAS data in `ADAS.h5`) | A readable DYON clone, directly usable as a template. State vector: W_e, W_i, I_p, I_MK2, n_D⁰, n_D⁺, every C and O charge state. Terms: P_oh = I_p² R_p/V_p, with R_p = 2R/a² × 5×10⁻⁵ × 10 × Z_eff T_e^{−3/2}; P_rad as in §1.2 (PLT, SCD·χ, PRB, −ACD·χ); recycling c1 = 1.1, c2 = 0.05, c3 = 0.1; Y_D→C = 0.015, Y_O→C = Y_O→O = 1; τ_⊥ without the exp(a/λ_ii) factor. **Possible sign inconsistency:** the D-atom CX term enters as +V_n·cx in `DeuteriumAtomBalance.py`, while [K12] eq. 2.27 has −V_n^D Σ R_cx n_D⁰ n_I. Verify before reuse |
| [chalmersplasmatheory/DREAM](https://github.com/chalmersplasmatheory/DREAM) | C++, MIT | Disruption and runaway framework that STREAM extends |
| [VEST-Tokamak/vaft](https://github.com/VEST-Tokamak/vaft) (`vaft/formula/startup.py`) | Python, Apache-2.0 | Formula library, not a time-dependent model: Townsend/Lloyd field E = 1.25×10⁴ p/ln(510 p L) (Torr, m); Lloyd figure of merit E_φB_φ/B_p > 1000 V/m (ohmic) or > 100 V/m (ECH); closed-box n_D⁰; barrier P_RIB = V_V P_RI n0²/4; flux-closure margin μ0 E_t a/(2 B_stray η) > 1 **(code)** |
| [IdaEkmark/RunawayKandidat](https://github.com/IdaEkmark/RunawayKandidat) | Python, no licence | Bachelor-thesis scripts on start-up runaways (a de Vries reproduction, radial variants). Not reviewed in detail |

DYON, SCENPLINT, BKD0 and BBS0D have no public repository that I could find. The BBS0D paper says only that the code is MATLAB [L25].

---

## Recommendations for the GOLEM model

Ordered by expected effect on the failure statistics.

1. **Model the open field lines in the 0D start-up phase.** This is DYON-standard and is the main reason the 1D model never fails.
   - Use τ_p = [C_s/L_f + 2D_Bohm/a²]⁻¹ with L_f = 0.25 a (B_t/B_⊥) exp(I_p/I_ref), and τ_E,e = τ_p until closed flux surfaces form.
   - Do not use the n^0.48 q^0.28 scaling in this phase.
   - **I_ref for GOLEM (my estimate):** closed surfaces need B_p(a) > B_⊥, so I_ref ≈ 2π a B_⊥/μ0 ≈ 0.43 kA per mT of stray field. That is 0.4–2 kA for B_⊥ = 1–5 mT, not JET's 100 kA.
   - At B_⊥ ≈ 1 mT, L_f ≈ 8 m and τ_∥ ≈ 0.2 ms, much shorter than τ_Bohm ≈ 2 ms (my estimate).
   - The Lloyd figure of merit for GOLEM is E_φB_t/B_⊥ ≈ (2 V/m)(0.4 T)/(1 mT) ≈ 800 V/m. This is close to the 1 kV/m ohmic threshold, which suggests GOLEM is marginal and sensitive to B_⊥. GOLEM uses electron-gun pre-ionization [SI21], which lowers that threshold.
2. **Separate vessel and plasma volumes in the neutral balance.**
   - n_H⁰ evolves in γ_n V_V with V_V ≈ 0.079 m³ (vessel, r0 = 0.1 m) against V_p ≈ 0.057 m³.
   - Include the neutral penetration volume V_n(λ_iz) per species.
   - At GOLEM, λ_iz ≈ v₀/(n_e S) ≈ 0.27 m for 3 eV H atoms at n_e = 3×10¹⁸ and 10 eV (my estimate). This is larger than a, so V_n ≈ V_p for most of burn-through. Screening matters only once n_e ≳ 5–10×10¹⁸ and T_e ≳ 20–30 eV.
   - Wall release: D recycling Y_D(t) = c1 − c2(1 − e^{−t/c3}), with c1 ≈ 1.0–1.1 as a wall-state parameter.
3. **Replace the Gaussian L_z(T_e) with C and O charge-state balances** (6 + 8 ODEs plus H) using OpenADAS SCD/ACD/PLT/PRB. PYDYON is a ready template.
   - GOLEM's n_e τ ≈ 10¹⁵ m⁻³ s is strongly non-coronal.
   - Add N if spectroscopy supports it.
   - For the stainless-steel GOLEM liner, treat impurities as an **initial inventory** (desorbed O/C/H₂O, fractions 0.1–10 % of the H fill) plus O full recycling (Y_O^O = 1) and C non-recycling (Y_C^C = 0), as in [K12] and [K26]. Use a small Y_H→C (0.01–0.03) only if carbon deposits are expected.
4. **Use a composite handover criterion.** Hand over to 1D when all of these hold:
   - ionization degree > 0.95;
   - past the P_rad peak, with P_oh > 1.2 (P_rad + P_iz);
   - I_p > I_ref;
   - O and C mean charge beyond the strongly radiating shells.

   Keep T_e > 30 eV only as a check. At handover, carry over the impurity charge-state inventory, the neutral inventory (as an edge source) and a broad current profile (DYON assumes a flat profile, l_i = 0.5). Do not start from a peaked hot core: JET data show that edge-cold, core-hot profiles form during burn-through [DV13], but 0D quantities still fix the inventories.
5. **Restructure the failure scatter as a hierarchical model** instead of one lognormal f_imp:
   - session-level wall state: initial O/C inventory and recycling c1;
   - shot-level prefill error (GOLEM pressure is not exact; DYON needed 0.1–1.35 gauge factors);
   - B_⊥ (iron-core remanence, vessel current I ≈ U_loop/R_vessel, Bt–Et delay T_CD);
   - shot history (raise the impurity inventory after a failed or disrupted shot, decay it with shot number after glow discharge or baking).

   Fit these to the per-session failure rates (0–44 %) and to correlation with p₀, U_loop, T_CD and position in the session. JET shows failures cluster after deconditioning events [DV13].
6. **Classify failure modes in the model and in the data**: no breakdown; burn-through failure (Dα high, I_p not rising, T_e < 10–20 eV); early loss of position or equilibrium (radial-field index, cf. KSTAR [MU13]); runaway-dominated (E/E_D > 3 % sustained [H22]). GOLEM's "ends before 10 ms" label mixes these together.
7. **Sanity checks.** Townsend field per Lloyd, E ≥ 1.25×10⁴ p/ln(510 p L_f) (p in Torr), with L_f from the same B_⊥. The hydrogen-only barrier energy is about 2–3 J at 10 mPa. If the model fails without impurities, the transport assumptions are wrong.

---

### References (short keys)
- [K12] Kim, Fundamenski, Sips, NF 52 (2012) 103016; preprint [EFDA-JET-PR(12)06](https://scipub.euro-fusion.org/wp-content/uploads/2014/11/EFDP12006.pdf)
- [K13] Kim, Sips et al., NF 53 (2013) 083024, [arXiv:1309.4890](https://ar5iv.labs.arxiv.org/html/1309.4890)
- [K13b] Kim, Sips, de Vries, PPCF 55 (2013) 124032, [arXiv:1403.0380](https://arxiv.org/abs/1403.0380)
- [K22] Kim et al., NF 62 (2022) 126012, [doi:10.1088/1741-4326/ac9194](https://doi.org/10.1088/1741-4326/ac9194)
- [K24] Kim et al., NF 64 (2024) 126010 (MAST-U operating space), not read
- [K26] Kim et al., NF (2026) in press, [doi:10.1088/1741-4326/ae3caa](https://doi.org/10.1088/1741-4326/ae3caa) (UKAEA accepted manuscript)
- [FEC20] Kim et al., IAEA FEC 2020 contribution 695, [conferences.iaea.org](https://conferences.iaea.org/event/214/contributions/17228/contribution.pdf)
- [H22] Hoppe et al., JPP 88 (2022) 905880317, [arXiv:2203.09900](https://arxiv.org/abs/2203.09900)
- [L25] Li et al., NF 65 (2025) 066017, [doi:10.1088/1741-4326/add1f0](https://doi.org/10.1088/1741-4326/add1f0)
- [DV13] de Vries et al., NF 53 (2013) 053003; preprint [EFDA-JET-PR(12)30](https://scipub.euro-fusion.org/wp-content/uploads/2014/11/EFDP12030.pdf)
- [MU13] Mueller, Phys. Plasmas 20 (2013) 058101, [PPPL-4836](https://bp-pub.pppl.gov/pub_report/2013/PPPL-4836.pdf)
- [SI21] Siusko et al., Ukr. J. Phys. 66 (2021) 231, [doi:10.15407/ujpe66.3.231](https://doi.org/10.15407/ujpe66.3.231)
- [IAEA14] Granucci et al., IAEA FEC 2014 EX/P2-51 abstract, [conferences.iaea.org](https://conferences.iaea.org/event/46/contributions/8185/contribution.pdf)

### PDFs needed (not read: paywalled or blocked)
1. Lloyd, Jackson, Taylor et al., "Low voltage Ohmic and electron cyclotron heating assisted start-up in DIII-D", NF 31 (1991) 2031, doi:10.1088/0029-5515/31/11/001. Origin of the Townsend/Lloyd breakdown criteria and of the E·B_t/B_p figure of merit.
2. Lloyd, Carolan, Warrick, "ECRH-assisted start-up in ITER", PPCF 38 (1996) 1627. Original 0D burn-through equations, the ancestor of BKD0 and DYON.
3. Kim et al., "Benchmarking of codes for plasma burn-through in tokamaks", NF 60 (2020) 126049, doi:10.1088/1741-4326/abb95c. Term-by-term differences between DYON, SCENPLINT and BKD0; effects of volume and eddy currents.
4. Gribov et al., ITER Physics Basis ch. 8, NF 47 (2007) S385, doi:10.1088/0029-5515/47/6/S08. SCENPLINT and the ITER initiation criteria.
5. de Vries & Gribov, "ITER breakdown and plasma initiation revisited", NF 59 (2019) 096043, doi:10.1088/1741-4326/ab2ef4. Size scaling of breakdown and burn-through limits.
6. Granucci et al., NF 55 (2015) 093025, doi:10.1088/0029-5515/55/9/093025. BKD0 equations.
7. Carolan & Piotrowicz, Plasma Phys. 25 (1983) 1065, doi:10.1088/0032-1028/25/10/001. Non-coronal L_z(n_e τ) for C and O.
8. H.-T. Kim, PhD thesis, Imperial College 2013, doi:10.25560/18082. The full DYON derivation. The repository serves a JavaScript page instead of the PDF.
9. Valovič, "Convective losses during current initiation in tokamaks", NF 27 (1987) 599. Stray-field E×B losses, relevant to GOLEM.
10. Kim et al., NF 64 (2024) 126010 (MAST-U operating space) and Chen et al., NF 65 (2025) 076043 (EAST sputtering models). Possibly open access; not read.
