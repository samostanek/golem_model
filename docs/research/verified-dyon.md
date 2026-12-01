# DYON burn-through model: equations checked against the page images

Research note, 2026-12-01. Sources, all three read in full:

- **[K12]** H.-T. Kim, W. Fundamenski, A.C.C. Sips, *Enhancement of plasma burn-through simulation and validation in JET*, NF 52 (2012) 103016. File `pdfs/Kim_2012_Nucl._Fusion_52_103016.pdf`.
- **[K22]** H.-T. Kim et al., *Development of full electromagnetic plasma burn-through model and validation in MAST*, NF 62 (2022) 126012. File `pdfs/Kim_2022_Nucl._Fusion_62_126012.pdf`.
- **[K26]** H.-T. Kim et al., *Multi-machine validation of plasma initiation modelling and prospects for future devices*, NF (2026), doi:10.1088/1741-4326/ae3caa (accepted manuscript). File `pdfs/KIMETAL_2026_NUCL-_FUSION_10-1088_1741-4326_AE3CAA.PDF`.

**How the equations were checked.** Each equation below was read from a rendered page image (pdftoppm, 130–300 dpi), not from the text layer. Each is marked "(read from page image, PDF p. N, eq. M)".
- PDF page numbers count the download cover sheet as p. 1. For [K12] and [K22], PDF p. = journal page + 1. For [K26], PDF p. = manuscript "Page N of 15" + 1.
- Equations that have no number in the paper are marked "unnumbered".
- "My note" marks my own comments. "My estimate" marks numbers I derived for GOLEM. Neither comes from a paper.

**Units in [K12].** All quantities are SI, except two:
- the prefill pressure p is in Torr;
- temperatures in the equations are in joules, unless "(eV)" is written explicitly.

---

## 1. Energy balance

### 1.1 Electron energy

3/2 · d(n_e T_e)/dt = P_oh + P_aux − (P_iz + P_rad) − P_equi − P_conv^e
(read from page image, PDF p. 4, eq. 2.7 [K12]; the same form appears in [K22] PDF p. 7, inside eq. 8, written with "P_econ")

- In [K12] and [K22], P_aux = 0: ohmic heating only.
- All ohmic power is assumed to go to the electrons.

**Ohmic power per unit volume:** P_oh = I_p² R_p / V_p (read from page image, PDF p. 4, eq. 2.8 [K12])

**Plasma resistance (Spitzer):** R_p = 5×10⁻⁵ × lnΛ × Z_f × (2R/a²) × T_e^(−3/2) (eV) (read from page image, PDF p. 4, eq. 2.5 [K12])
- Z_f is the effective charge: Z_f = Σ_A Σ_z n_A^{z+} z² / Σ_A Σ_{z≥1} n_A^{z+} z (read from page image, PDF p. 4, eq. 2.6 [K12]).
- My note: 2R/a² = 2πR/(πa²), i.e. a circular cross-section is assumed. lnΛ is left as a symbol in the paper.

**Ionization loss.** Neutral ionization is weighted by V_n^A/V_p. Ion stages carry no volume factor.

P_iz = Σ_A (V_n^A/V_p) R_{A,iz}^{0→1+} W_A^{0→1+} n_e n_A^0 + Σ_A Σ_{z≥1} R_{A,iz}^{z+→(z+1)+} W_A^{z+→(z+1)+} n_e n_A^{z+}
(read from page image, PDF p. 4, eq. 2.9 [K12])

- W_A is the ionization energy of each step.
- R and P are ADAS rate and power coefficients.

**Radiation loss.** The recombination potential energy is subtracted from the recombination radiation.

P_rad = Σ_A (V_n^A/V_p) P_{A,line}^0 n_e n_A^0 + Σ_A Σ_{z≥1} ( P_{A,line}^{z+} + P_{A,RB}^{z+→(z−1)+} − R_{A,rec}^{z+→(z−1)+} W_A^{(z−1)+→z+} ) n_e n_A^{z+}
(read from page image, PDF p. 5, eq. 2.10 [K12])

- Optically thin plasma is assumed.

**Equilibration:** P_equi = 7.75×10⁻³⁴ (T_e(eV) − T_i(eV)) · n_e lnΛ / T_e^{3/2}(eV) × ( Σ_A Σ_{z≥1} n_A^{z+} z² / M_A ) (read from page image, PDF p. 5, eq. 2.11 [K12])
- M_A is the ion mass in amu.

**Electron convective loss:** P_conv^e = (3/2) n_e T_e / τ_e, with τ_e = τ_D (read from page image, PDF p. 5, eq. 2.12 [K12])
- **Energy confinement equals particle confinement.** There is no separate τ_E in any of the three papers.

### 1.2 Ion energy

3/2 · d(n_i T_i)/dt = P_equi − P_CX − P_conv^i (read from page image, PDF p. 5, eq. 2.13 [K12])

- n_i = n_D^{1+} + Σ_I Σ_{z≥1} n_I^{z+}, and T_i = T_D^{1+} = T_I^{z+} (read from page image, PDF p. 5, eq. 2.14 [K12]).

**Charge-exchange loss:** P_cx = (V_n^D/V_p) · ( (3/2) n_D^0 (T_i − T_0) Σ_A R_{A,cx}^{1+→0} n_A^{1+} ) (read from page image, PDF p. 5, eq. 2.15 [K12])
- T_0 = 0.026 eV: the D atoms are at room temperature.
- D is the only electron donor.
- As printed, only the 1+ stages appear in the sum.

**Ion convective loss:** P_conv^i = Σ_A Σ_{z≥1} (3/2) n_A^{z+} T_i / τ_D (read from page image, PDF p. 5, eq. 2.16 [K12])

**Electron density** from quasi-neutrality: n_e = Σ_A Σ_{z≥1} z n_A^{z+} (read from page image, PDF p. 8, eq. 2.36 [K12])

---

## 2. Particle confinement and connection length

### 2.1 [K12]: the formula-based model used by 0D codes

**Connection length with no plasma current:** L_f = 0.25 × a × B_φ/B_z (read from page image, PDF p. 6, unnumbered, §2.4.3 [K12])

**Connection length as I_p rises:** L_f = 0.25 × a(t) × (B_φ / B_z(t)) × exp( I_p(t)/I_ref ) (read from page image, PDF p. 6, eq. 2.19 [K12])

**What B_z is.** B_z(t) is the stray field. The paper says it is "composed of" the vertical field B_v (about 10⁻³ T at JET at t = 0) and the error field B_eddy from the vessel eddy current.
- **The paper gives no rule for combining B_v and B_eddy** (no sum, no quadrature).

**Eddy-current field**, approximated at the midpoint between the plasma centre and the MK2 ring:
B_eddy(t) = μ0/(π l_MK2) · I_MK2(t) (read from page image, PDF p. 6, unnumbered [K12])
- l_MK2 is the distance from the plasma-column centre to the MK2 structure.

**How I_ref was chosen.**
- Closed surfaces are generally seen at about 100 kA in JET.
- To suppress the stray field, I_p must exceed the vessel eddy current.
- MK2 resistance is 7.5×10⁻⁴ Ω and V_loop is about 25 V, so the maximum MK2 current is about 33 kA.
- On that basis I_ref = 100 kA, about 3× the maximum eddy current (text, PDF p. 6).
- **I_ref is therefore an empirical, machine-specific choice.** No formula is given.

**Parallel loss:** τ_D,∥ = L_f / C_s, with C_s = √((T_e + T_i)/m_D) (read from page image, PDF p. 6, eqs. 2.20–2.21 [K12])
- m_D = 2 × 1.66×10⁻²⁷ kg.
- T is in joules.
- The model assumes transonic ambipolar flow to the wall, as in the SOL.

**Perpendicular loss (Bohm):** v_Bohm(t) = 2D_Bohm(t)/a(t), with D_Bohm(t) = (1/16) T_e(eV)/B_φ; then τ_D,⊥ = a(t)/v_Bohm(t) (read from page image, PDF p. 6, eqs. 2.22–2.24 [K12])
- Equivalently, τ_D,⊥ = a²/(2D_Bohm).
- **There is no exp(a/λ) or other extra factor in [K12].**

**Combined:** 1/τ_D = 1/τ_D,∥ + 1/τ_D,⊥ (read from page image, PDF p. 6, eq. 2.25 [K12])

**Impurities** use the same confinement: τ_I = τ_D (read from page image, PDF p. 7, eq. 2.29 [K12]).
- Justification: the impurity parallel velocity is about C_s (appendix eq. A.2, text). With JET values (T_e ≈ 10 eV, L_f ≈ 1000 m), C_s ≈ 25 km/s, and the friction and thermal-force correction is only a few m/s.
- Bohm diffusion depends only on T_e, so τ_I,⊥ = τ_D,⊥ as well.

**Switching between regimes.** There is no explicit switch.
- The change from parallel-dominated to Bohm-dominated loss happens smoothly through exp(I_p/I_ref).
- [K12] Fig. 5 (JET #77210) shows τ_∥ dominant over about 0–0.1 s, then τ_⊥ dominant.
- τ_e = τ_D throughout.

### 2.2 [K22]: field-line-traced model (replaces L_f(I_p))

τ_p⁻¹ = τ_p,∥⁻¹ + τ_p,⊥⁻¹;
τ_p,∥ = (⟨L_open⟩/C_s) × (# of open field lines / # of total field lines);
C_s = √((T_e + T_i)/m_D);
τ_p,⊥ = a/v_Bohm, with v_Bohm = (1/8) T_e(eV) / (a(m) B_φ(T))
(read from page image, PDF p. 10, eq. 17 [K22])

- v_Bohm here is the same as 2D_Bohm/a in [K12].
- [K22] presents this as better grounded in physics than the L_f(I_p) formula (PDF p. 10).

**My note: the open-fraction factor looks inverted.** As printed, it multiplies τ_∥ by N_open/N_total. That makes τ_∥ go to 0 as the field lines close.
- The physically sensible form is 1/τ_∥ = (C_s/⟨L_open⟩)(N_open/N_total).
- Treat the printed form with caution. I could not resolve this from the paper.

**Lengths and the averaged field on each line.**
- L_open = N Δl along each traced field line (eq. 11). Δl = 5 cm for MAST.
- A closed field line counts as L_open = ∞.
- ⟨E_∥⟩ = Σ_k E_∥,k / N, with E_∥ = B_φ/√(B_φ²+B_R²+B_Z²) × E_φ (read from page image, PDF p. 9, eq. 12 [K22]).

**Townsend criterion** (read from page image, PDF p. 10, eq. 13 [K22]; same as [K12] eq. 1.1, text layer, PDF p. 2):
E_Townsend (V/m) = 1.25×10⁴ p(Torr) / ln(510 p(Torr) L_open(m)) = 93.758 p(Pa) / ln(3.825 p(Pa) L_open(m))
- [K26] adds one detail (text, PDF p. 9): DYON uses 0.5 × L_open in this test, to allow for random seed-electron starting points.

### 2.3 [K26]

- **No new transport equations.**
- **The Paschen estimate uses L_f = 0.25 a B_φ/B_⊥** (read from page image, PDF p. 5, inline). It is combined with V_loop = 2πR × 93.76 p0 / ln(3.83 p0 L_f), with p0 in Pa, and B_⊥ = 1 mT is assumed.
- [K26] finds that this estimate puts the lower p0 limit "far higher" than the observed failed breakdowns. It concludes that L_f is not a valid measure for predicting Townsend breakdown (PDF p. 5).
- **Table 1 L_f values** (read from page image, PDF p. 5):

| Device | L_f (m) |
|---|---|
| MAST-U | 75 |
| EAST | 311 |
| DIII-D | 292 |
| KSTAR | 315 |
| VEST | 12 |

---

## 3. Volumes

### 3.1 [K12] (prescribed volume)

- V_p, R(t), a(t) and the cross-section A_p(t) are taken from EFIT for JET #77210 (text, PDF p. 9).
- The paper says EFIT errors early in the discharge spoil the comparison before about 0.15 s.

**Neutral volume inside the plasma, per species A** (read from page image, PDF p. 5, unnumbered, §2.4.2 [K12]):
V_n^A = 2πR(πκa² − πκ(a − λ_{A,iz})²) if λ_{A,iz} ≤ a; V_n^A = V_p if λ_{A,iz} > a
- κ is the elongation.
- **[K12] does not give a formula for λ_{A,iz}.**

**Neutral volume coefficient:** γ_n^A = 1 − (V_p − V_n^A)/V_V (read from page image, PDF p. 5, eq. 2.18 [K12])
- The total neutral volume is γ_n^A V_V, i.e. the vessel volume minus the part of the plasma that neutrals cannot reach.
- Fig. 1 (PDF p. 6) shows nested zones: a no-neutral core, then V_n^I (impurity neutrals), then V_n^D (D neutrals), all inside V_p, which is inside V_V.

### 3.2 [K22] and [K26] (computed volume)

**Poloidal flux on the grid** from all coil, vessel and plasma currents (read from page image, PDF p. 9, eqs. 9–10 [K22]):
- ψ(R_grid, Z_grid) = Σ M I_c + Σ M I_v + M I_p (eq. 9).
- B_R = −(1/(2πR)) ∂ψ/∂Z and B_Z = (1/(2πR)) ∂ψ/∂R (eq. 10).
- V_loop(R_grid, Z_grid) = −Σ M dI_c/dt − Σ M dI_v/dt − M dI_p/dt − (∂M/∂R)(∂R/∂t) I_p − (∂M/∂Z)(∂Z/∂t) I_p (eq. 10).
- E_φ = V_loop/(2πR_grid) (eq. 10).
- B_φ = B_φ(R0)R0/R.

**Which field lines count as plasma.**
- Field lines are traced from 50 mid-plane points every 1 ms (eq. 11).
- An open line is counted as plasma if ⟨E_∥⟩ ≥ E_Townsend.
- The volume inside closed field lines is always counted.

**Fitting an ellipse to the plasma region** (text, PDF p. 10):
- R_vol is the centre of mass of the plasma region.
- r_vol is the distance from R_vol to the first wall.
- κ = min( A/(π r_vol²), (max Z − min Z)/(2 r_vol) ).

**How the volume evolves.**
- Early on, the volume is dominated by open field lines and reaches the wall. As I_p rises, closed surfaces take over.
- MAST #27512 ([K22] Fig. 3c, PDF p. 7): V_p grows from 0 to about 12 m³ by about 7–10 ms, then falls to about 6 m³ (vessel V_V = 55 m³). It agrees with EFIT at 30–40 ms, when the field lines are fully closed.
- [K26] adds (text, PDF p. 11–12): closed surfaces form first locally around the I_p filament, which is placed mid-vacuum, then globally. As D neutrals deplete, fewer open lines pass the Townsend test, so the open-line volume is replaced by the closed-surface volume.

**Density dilution when V_p changes.**
- [K22] adds −(n/V_p) dV_p/dt to every ion equation: D⁺ and each impurity z ≥ 1 (read from page image, PDF pp. 8–9, eq. 8).
- **The neutral equations have no such term.**

---

## 4. Neutral and impurity balances

### 4.1 Deuterium atoms ([K12]; identical in [K22] eq. 8, which writes ⟨σv⟩ for R)

dn_D^0/dt = (1/(γ_n^D V_V)) · ( V_p R_{D,rec}^{1+→0} n_e n_D^{1+} − V_n^D R_{D,iz}^{0→1+} n_e n_D^0 − V_n^D Σ_I Σ_{z≥1} R_{I,cx}^{z+→(z−1)+} n_D^0 n_I^{z+} ) + Γ_{D,in}^{total} / (γ_n^D V_V)
(read from page image at 260 dpi, PDF p. 7, eq. 2.26 [K12]; and PDF p. 8, eq. 8 [K22])

**The charge-exchange term is negative in the D-atom equation and positive in the D-ion equation.** This was checked on both papers' page images.
- It describes D⁰ + I^{z+} → D⁺ + I^{(z−1)+}.
- D–D⁺ resonant charge exchange does not appear, because it does not change the particle counts.
- I did not inspect the PYDYON code. The papers have the CX loss term negative in the D-atom equation, so a "+" term in code would be a sign error.

**Recycled influx:** Γ_{D,in}^{total} = V_p Y_D^D n_D^{1+} / τ_D (read from page image, PDF p. 7, eq. 2.27 [K12])
- [K12] has no puffing or pumping.
- [K22] instead takes Γ_{D,in}^{total}(t) as an input: 0.1 × the measured injected rate, delayed 10 ms (Table 1 and text, PDF pp. 5, 13).

**D ions** (read from page image, PDF p. 7, eq. 2.28 [K12]; [K22] eq. 8 adds the dilution term):

dn_D^{1+}/dt = (V_n^D/V_p) R_{D,iz}^{0→1+} n_e n_D^0 − R_{D,rec}^{1+→0} n_e n_D^{1+} + (V_n^D/V_p) Σ_I Σ_{z≥1} R_{I,cx}^{z+→(z−1)+} n_D^0 n_I^{z+} − n_D^{1+}/τ_D [ − (n_D^{1+}/V_p) dV_p/dt in [K22] ]

**Recycling coefficient:** Y_D^D(t) = c1 − c2 (1 − exp(−t/c3)) (read from page image, PDF p. 5, eq. 2.17 [K12])
- Y_D^D(0) = c1, and it tends to c1 − c2.
- JET #77210: c1 = 1.1, c2 = 0.09, c3 = 0.1 (s), fitted to that shot (text, PDF p. 9).
- [K22]: Y_D^D = 1 (Table 1, read from page image, PDF p. 5).

### 4.2 Impurities (one equation per charge state)

**Neutral impurity atoms** (read from page image, PDF p. 8, eq. 2.32 [K12]; same in [K22] eq. 8):
dn_I^0/dt = −(V_n^I/(γ_n^I V_V)) R_{I,iz}^{0→1+} n_e n_I^0 + (V_p/(γ_n^I V_V)) R_{I,rec}^{1+→0} n_e n_I^{1+} + (V_n^D/(γ_n^I V_V)) R_{I,cx}^{1+→0} n_D^0 n_I^{1+} + Γ_{I,in}^0/(γ_n^I V_V)

**z = 1** (read from page image, PDF p. 8, eq. 2.33 [K12]):
dn_I^{1+}/dt = (V_n^I/V_p) R_{I,iz}^{0→1+} n_e n_I^0 − R_{I,iz}^{1→2+} n_e n_I^{1+} + R_{I,rec}^{2+→1+} n_e n_I^{2+} − R_{I,rec}^{1+→0} n_e n_I^{1+} + (V_n^D/V_p) R_{I,cx}^{2+→1+} n_D^0 n_I^{2+} − (V_n^D/V_p) R_{I,cx}^{1+→0} n_D^0 n_I^{1+} − n_I^{1+}/τ_I

**General z ≥ 1** (read from page image, PDF p. 8, eq. 2.34 [K12]; [K22] eq. 8 adds −(n_I^{z+}/V_p) dV_p/dt):
dn_I^{z+}/dt = R_{I,iz}^{(z−1)+→z+} n_e n_I^{(z−1)+} − R_{I,iz}^{z+→(z+1)+} n_e n_I^{z+} + R_{I,rec}^{(z+1)+→z+} n_e n_I^{(z+1)+} − R_{I,rec}^{z+→(z−1)+} n_e n_I^{z+} + (V_n^D/V_p) R_{I,cx}^{(z+1)+→z+} n_D^0 n_I^{(z+1)+} − (V_n^D/V_p) R_{I,cx}^{z+→(z−1)+} n_D^0 n_I^{z+} − n_I^{z+}/τ_I

- The system is solved as a tridiagonal matrix (eq. 2.35, page image, PDF p. 8).
- Only the 0 → 1+ step carries V_n^I/V_p. Charge exchange carries V_n^D/V_p.

**Wall sources** (read from page image, PDF p. 7, eqs. 2.30–2.31 [K12]):
- Impurity influx: Γ_{I,in}^0 = V_p Σ_A Σ_{z≥1} Y_A^I n_A^{z+}/τ_A.
- Ion outflux: Γ_{A,out}^{z+} = V_p n_A^{z+}/τ_A.
- Y_A^I is the yield of neutral I released by incident ion A, the same for every charge state.

**Table 2 of [K12]: yields and recycling for the carbon wall** (read from page image, PDF p. 7):

| Released atom ← incident ion | D¹⁺ | C^{z+} | O^{z+} |
|---|---|---|---|
| D⁰ | eq. 2.17 | 0 | 0 |
| C⁰ | Y_D^C = 0.03 | Y_C^C = 0 | Y_O^C = 1 |
| O⁰ | 0 | 0 | Y_O^O = 1 |

- **Y_D^C = 0.03 is chemical sputtering.** Lab data give less than 0.03 at about 500 K, and chemical sputtering dominates for D below 100 eV.
- **O on C releases CO** with a yield of about 1, so Y_O^O = Y_O^C = 1.
- **Recycling is set by volatility:** C does not recycle (0) and O fully recycles (1).
- **Physical sputtering formulas do not appear in these three papers.** [K12] only notes that a Be wall needs physical sputtering.

**Metal walls ([K26], text, PDF p. 7).**
- Chemical sputtering from W is ignored, and physical sputtering is ignored because the ion energy is below threshold (T_i < 100 eV).
- The main impurity source is impurities left in the prefill gas or loosely attached to the wall, released when Townsend breakdown occurs.
- They are modelled as **initial O = 0.1 % of the prefill**.
- Li and B physical sputtering were tested at EAST and had little effect on the operating space, but this assumed no initial Li or B. A few % initial B could shrink the operating space.

**Initial impurity content used in each paper.**

| Paper | Initial impurity | Source of value |
|---|---|---|
| [K12] | n_O^0(0) = 0.01 n_D^0(0), i.e. **1 % O**; n_C^0(0) = 0 | Table 3, page image, PDF p. 9 |
| [K22] | 0.1 % O (5.55×10¹⁴ m⁻³); C = 0 | Table 1 |
| [K26] | 0.1 % O for all machines; 2 % O needed for some failed shots | Table 2 |

- **[K26] contradicts itself:** the Fig. 6 caption (PDF p. 10) says "1% initial oxygen" for the default setup, while the text and Table 2 say 0.1 %.

---

## 5. Circuit model

### 5.1 [K12] two-ring model (plasma + MK2)

(read from page image, PDF p. 4, eqs. 2.1–2.4 [K12])
- V_l = I_p R_p + L_p dI_p/dt + M dI_MK2/dt (eq. 2.1).
- V_l = I_MK2 R_MK2 + L_MK2 dI_MK2/dt + M dI_p/dt (eq. 2.2).
- L_p = μ0 R ( ln(8R/a) + l_i/2 − 2 ) (eq. 2.3).
- l_i = 2∫₀^a B_θ² r dr / (a² B_θa²) (eq. 2.4). For the flat current profile assumed, l_i = 0.5.

The same applied loop voltage V_l drives both rings.

**[K12] Table 1 (JET)** (read from page image, PDF p. 4):

| Ring | L (H) | M (H) | R (Ω) |
|---|---|---|---|
| Plasma | 6.09×10⁻⁶ | 2.49×10⁻⁶ | R_p(T_e, Z_f) |
| MK2 | 9.1×10⁻⁶ | 2.49×10⁻⁶ | 7.5×10⁻⁴ |

- **The eddy current matters only through B_eddy**, which shortens L_f (§2.1).
- [K12] notes that the two-ring model is JET-specific. Other machines need a 2D or 3D electromagnetic calculation (text, PDF p. 12).

### 5.2 [K22] full circuit

**Base system:** V = R I + M dI/dt over all coils and passive elements (eq. 1).

**System extended with I_p** (read from page image, PDF p. 4, eq. 3 [K22]):
dI_cvp/dt = M_cvp⁻¹ ( V_cvp − ( R_cvp + (∂M_cvp/∂R)(∂R/∂t) + (∂M_cvp/∂Z)(∂Z/∂t) + dL_p/dt ) I_cvp )
- V = 0 for vessel elements and for the plasma.
- Eq. 5 is the variant used when the coil currents are given as input.

**Plasma row** (read from page image, PDF p. 7, eqs. 6–7 [K22]):
- dI_p/dt = (1/L_p) ( V_loop − R_p I_p − (dL_p/dt) I_p ) (eq. 6).
- V_loop ≡ −dψ_cv/dt = −( M_pᵀ dI_cv/dt + (∂M_pᵀ/∂R)(∂R/∂t) I_cv + (∂M_pᵀ/∂Z)(∂Z/∂t) I_cv ) (eq. 7).

**Plasma inductance.**
- Conventional tokamak: L_p = μ0 R_vol ( ln( 8R_vol/(r_vol κ²) ) + l_i/2 − 2 ) (read from page image at 300 dpi, PDF p. 10, eq. 14 [K22]). Note the κ² inside the log, which [K12] eq. 2.3 does not have.
- Spherical torus: eqs. 15–16 (Hirshman–Neilson form with f_A, f_B), read from page image, PDF p. 10.

**Plasma position.** R and Z are prescribed as input. There is no force balance.

**How eddy currents create stray fields in [K22].**
- The eddy currents I_v enter ψ (eq. 9), and so B_R and B_Z on the grid.
- They change both L_open and which lines pass the Townsend test.
- There is no separate B_⊥ formula.

**Passive-element resistivity ([K26], text, PDF p. 6).**
- Resistivities were raised above nominal (e.g. 7.2×10⁻⁷ Ω m for stainless steel) to mimic 3D ports in the 2D model.
- They were calibrated against flux-loop V_loop.

**Iron core.** [K26] left JET out of the database because its iron core complicates the ψ-map calculation (text, PDF p. 13).
- My note: GOLEM also has an iron-core transformer.

---

## 6. Parameter values and validation

### 6.1 [K12] (JET #77210, carbon wall)

**Initial conditions (Table 3, read from page image, PDF p. 9):**
- T_e(0) = 1 eV, T_i(0) = 0.03 eV.
- n_D^0(0) = 2.78×10²² p(Torr).
- n_e(0) = 5.56×10¹⁹ p(Torr), i.e. 0.2 % ionization.
- n_C^0(0) = 0, n_O^0(0) = 0.01 n_D^0(0).
- J_p(0) = 382.5 × E (V/m), I_MK2(0) = 0.

**Where the 0.2 % comes from** (Papoular criterion; read from page image, PDF p. 9, eqs. 3.1–3.7):
- n_ec σ_{e−i} = (n_a − n_ec) σ_{e−a}, with σ_{e−i} ≈ 1.5×10⁻¹⁶ T_e⁻²(eV) and σ_{e−a} ≈ 3×10⁻¹⁹ T_e^{−0.5}(eV).
- This gives γ_c/(1−γ_c) ≈ 2×10⁻³ T_ec^{3/2}(eV), so γ_c ≈ 0.002 at 1 eV.
- J_c = e n_ec · 43 E/p ≈ 382.5 E.

**Results.**
- I_p reaches about 0.8 MA at 0.5 s, as measured.
- The radiation barrier of about 250 kW and its width match bolometry.
- The growth and decay of the C²⁺ 465 nm line are reproduced.
- Before 0.15 s, T_e and n_e disagree, which the authors attribute to EFIT errors.
- In shots #77211–77215 the I_p rise was slightly overestimated.

**What-if runs.**
- **Without parallel transport:** the radiation barrier is much lower (less D outflux means less sputtered C), T_e is higher and n_e lower. I_p hardly changes, because of the L_p dI_p/dt term.
- **Without the MK2 ring:** L_f is much longer and τ_p longer, with a similar trend.

### 6.2 [K22] (MAST #27512 and 34 direct-induction shots)

**Table 1 (read from page image, PDF p. 5):**
- T_e(0) = 3 eV, T_i(0) = T_n = 0.026 eV.
- γ(0) = 0.01, from γ = 2×10⁻³ T_e^{1.5} (text, PDF p. 13).
- p = 1.2 mPa, i.e. 0.75 × the measured value.
- n_D^0(0) = 5.5×10¹⁷ m⁻³.
- Y_D^D = 1, Y_D^C = 0.03, Y_C^C = 0, Y_O^O = 1, 0.1 % O.
- V_V = 55 m³, l_i = 0.5, B_φ = 0.4 T at R = 1 m.
- 50 field lines, Townsend check every 1 ms.
- Fuelling = 0.1 × the injected rate.

**Prefill density** (read from page image, PDF p. 13, eq. 18 [K22]): n_D^0 (m⁻³) = 2 × p(Pa) / (T_n(eV) × 1.6×10⁻¹⁹)
- D₂ is treated as two atoms per molecule. Dissociation is not modelled.

**Results.**
- **Loop voltage and flux:** V_loop at the plasma matches FIESTA, and flux loops match at three positions.
- **Resistive vs inductive voltage:** V_res > V_ind until about 22 ms.
- **Sequence of burn-through:** D is fully ionized at about 8 ms. C³⁺ dominates at 15–20 ms with large losses, after which T_e rises.
- **Plasma volume:** V_p matches EFIT at 30–40 ms.
- **34-shot comparison:**
  - I_p agrees well at 20, 30, 40 and 50 ms.
  - T_e scatters more, within the Thomson-scattering error.
  - Where fuelling was high, n_e > 12×10¹⁸ m⁻³ is under-predicted by about 30 %, attributed to the constant 10 % fuelling efficiency.
- Thomson profiles are flat, which supports the 0D assumption.

### 6.3 [K26] (VEST, MAST-U, EAST, DIII-D, KSTAR; ITER prediction)

**Table 1 (read from page image, PDF p. 5):**

| Device | V_V (m³) | V_p (m³) | B_t (T) | Wall |
|---|---|---|---|---|
| VEST | 3.7 | 0.6 | 0.23 | stainless steel |
| MAST-U | 55 | 6 | 0.6 | C |
| EAST | 38 | 7.5 | 2.5 | W + Mo |
| DIII-D | 35 | 16 | 1.8 | C |
| KSTAR | 55 | 7.5 | 1.8 | C |

**p0 coefficient on the gauge reading** (Table 2, page image, PDF p. 7): MAST-U 0.1, EAST 1.35, DIII-D 0.25, KSTAR 0.2, VEST 0.5.

**How shots were classified in the experiments.**
- Success: I_p rises by a few tens of kA.
- Burn-through failure: strong Dα without an I_p rise.
- Townsend failure: no or weak Dα and I_p ≈ 0.
- In every device, Townsend failure sets the lower p0 limit. Burn-through failure sets the upper p0 limit and the lower V_loop limit.

**Results.**
- **Most shots are predicted correctly.**
- **Missed burn-through failures:** a few failed shots in MAST-U and VEST, near the lower V_loop limit, were predicted to succeed with 0.1 % O. With 2 % O they were predicted correctly.
- **Individual Townsend failures are often wrong.** The paper's suggested reasons are space charge, E×B convective loss, and the 0.5 L_open factor.
- **KSTAR** needed the ferromagnetic (Incoloy 908) ψ correction.
- **EAST:** no change up to 1 % O, after which the operating space shrinks from the upper p0 boundary.

**ITER prediction.**
- Feasible p0 window: 0.01–1.5 mPa.
- I_p starts to rise at 750 ms.
- Eddy currents reach about 1.3 MA.
- O⁵⁺ becomes dominant at 950 ms, so burn-through takes about 1 s.
- Burn-through fails with 5 % O.
- Extending the run into ramp-up needs a prescribed gas-puff waveform.

---

## 7. Disagreements with `burnthrough-startup.md`

Each item names the line in the note.

1. **Line 63: "[K12] multiplies τ_⊥ by an extra factor exp(a/λ_ii)".** Not in [K12]. Eq. 2.24 is τ_D,⊥ = a/v_Bohm with no extra factor (PDF p. 6). The factor may come from another source, such as [K13], which I did not read. PYDYON's omission agrees with [K12].
2. **Line 61: B_eddy = μ0 I_passive/(2π l).** [K12] has **μ0 I_MK2/(π l_MK2)**, a factor 2 larger. It is also a JET-specific midpoint approximation.
3. **Line 60: B_z = √(B_v² + B_eddy²).** [K12] gives no rule for combining the two fields; it says only that B_z is "composed of" them. The quadrature sum is not from the paper.
4. **Line 62: "I_ref = 100 kA, the current at which closed flux surfaces appear".** Partly right. [K12] chose I_ref as the current above which the stray-field effect strongly reduces, from closed surfaces seen at about 100 kA and a maximum eddy current of about 33 kA (= 25 V / 7.5×10⁻⁴ Ω), i.e. I_ref ≈ 3 × I_eddy,max.
   - The note's GOLEM estimate (I_ref ≈ 2πaB_⊥/μ0, line 204) is a different, untested criterion. The paper's own rationale suggests I_ref ~ (a few) × V_loop/R_vessel.
5. **Line 188: CX sign, "[K12] eq. 2.27 has −V_n^D Σ R_cx n_D⁰ n_I".** The sign is right, but the equation is **2.26**; eq. 2.27 is the recycled influx. The negative CX term in the D-atom equation (and positive in the D-ion equation) is confirmed on page images of both [K12] eq. 2.26/2.28 and [K22] eq. 8.
6. **Line 54: the λ_iz formula.** [K12] gives no λ_iz formula, so the PYDYON form √(2T_i/m)/(n_e SCD) has no source in these papers.
7. **Lines 40–43: neutral balance.** The note leaves out [K22]'s dilution term −(n/V_p) dV_p/dt on every ion species. It is needed whenever V_p(t) changes, as it does in GOLEM start-up.
   - "Plus a gas-puff term": [K12] explicitly has no puffing. [K22] uses 0.1 × the measured injection rate with a 10 ms delay.
8. **Line 93: Townsend field "(from text, verify)".** Now verified: 93.758 p/ln(3.825 p L_open) ([K22] eq. 13).
   - The note leaves out that DYON applies the test with 0.5 L_open ([K26] PDF p. 9).
   - It also leaves out [K26]'s conclusion that the L_f Paschen estimate fails to predict the Townsend limit. This weakens recommendation 7 (line 231), which uses L_f in a sanity check.
9. **Line 95: "the volume starts filling the vessel".** Overstated. In MAST the plasma region reaches the wall, but V_p peaks at about 12 m³ against V_V = 55 m³ ([K22] Fig. 3c).
10. **Line 18 and §1.3: [K22]'s confinement model.** Not described in the note. [K22] replaces L_f(I_p) with traced ⟨L_open⟩ × (N_open/N_total) (eq. 17), and that factor appears inverted as printed (§2.2).
11. **Line 202: "τ_E,e = τ_p until closed flux surfaces form".** In DYON, τ_e = τ_D at all times (eq. 2.12), and the transition is continuous through exp(I_p/I_ref). No paper switches to another τ_E after closed flux surfaces form.
12. **Line 14: Lloyd model values.** Confirmed: τ_E = 5×10⁻²¹ τ0 n_e with τ0 ≈ 0.2–2, and τ_p ≈ 5–50 ms.
    - **Line 15:** the SCENPLINT n_C/n_e = 0.013 + 0.03(1 − e^{−t/0.25}) formula is confirmed (page image, PDF p. 3).
13. **Initial O content.** The note quotes 0.1 % O for [K26] and for "DYON ITER/JET inputs" (line 177, from [K13b]). [K12]'s own JET validation used **1 % O** (Table 3).
    - [K26] contradicts itself (Fig. 6 caption says 1 %, text says 0.1 %).
14. **Line 69: Be-wall values (c1 = 0.9, c2 = −0.1) and Bohdansky sputtering.** These come from [K13] and are not in the three papers checked here; still unverified.
15. **Line 72: "Y_D^C = 0.03 … justified by lab data".** Essentially right. [K12] says the lab value is below 0.03 at about 500 K and takes 0.03 as a constant.
16. **Line 17: DYON plasma volume "prescribed from EFIT in 2012–13".** Confirmed.
    - The note does not mention that [K22]'s L_p formula (eq. 14) has κ² inside the log, unlike [K12] eq. 2.3.

The following items in the note were confirmed with no disagreement:
- electron and ion energy equations; P_rad with −ACD·W; V_n^A and γ_n^A;
- C_s, L_f(I_p), D_Bohm, 1/τ_D = 1/τ_∥ + 1/τ_⊥;
- c1 = 1.1, c2 = 0.09, c3 = 0.1; Y_O^O = Y_O^C = 1, Y_C^C = 0;
- γ ≈ 0.002, T_e = 1 eV, T_i = 0.03 eV, j = 382.5 E, the R_p formula;
- the [K26] claims: VEST R/a = 0.3/0.2 m, stainless wall, 2 % O; EAST > 1 %; ITER 5 % O; p0 factors 0.1–1.35; O⁵⁺ marking completion; the success and failure definitions.

---

## Implementation recipe for GOLEM

**Scope.** A minimal 0D burn-through phase in the [K12] form, with open-field-line loss through L_f(I_p), for hydrogen. The equations are copied from [K12]. Replacing D with H is my change: use m_H and ADAS H data.
- **Units:** SI; T in J inside the balances unless marked (eV); n in m⁻³; V in m³; I in A; B in T.

### State variables

- W_e = (3/2) n_e T_e and W_i = (3/2) n_i T_i.
- I_p, and I_v (one lumped liner/vessel ring).
- n_H^0 and n_H^{1+}.
- n_O^{z+} for z = 0…8, and optionally n_C^{z+} for z = 0…6.
- n_e from quasi-neutrality (eq. 2.36).

### Circuit (two rings, eqs. 2.1–2.3)

- U_l = I_p R_p + L_p dI_p/dt + M dI_v/dt
- U_l = I_v R_v + L_v dI_v/dt + M dI_p/dt
- L_p = μ0 R0 ( ln(8R0/a) + l_i/2 − 2 ), with l_i = 0.5.
- R_p = 5×10⁻⁵ lnΛ Z_eff (2R0/a²) T_e(eV)^{−3/2} (Ω).
- U_l is the measured GOLEM loop voltage (V).

### Electron energy (eqs. 2.7–2.12)

d(3/2 n_e T_e)/dt = I_p² R_p/V_p − P_iz − P_rad − P_equi − (3/2) n_e T_e/τ_p
- P_iz is eq. 2.9, P_rad is eq. 2.10, P_equi is eq. 2.11.
- The neutral terms are weighted by V_n^A/V_p.

### Ion energy (eqs. 2.13–2.16)

d(3/2 n_i T_i)/dt = P_equi − P_cx − Σ (3/2) n_A^{z+} T_i/τ_p, with P_cx = (V_n^H/V_p)(3/2) n_H^0 (T_i − T_0) Σ_A R_cx^{1+→0} n_A^{1+}, T_0 = 0.026 eV.

### Confinement (eqs. 2.19–2.25)

- L_f = 0.25 a (B_φ/B_⊥) exp(I_p/I_ref)
- τ_∥ = L_f / √((T_e + T_i)/m_H)
- τ_⊥ = a² / (2 D_Bohm), with D_Bohm = T_e(eV)/(16 B_φ) (m²/s)
- 1/τ_p = 1/τ_∥ + 1/τ_⊥
- τ_I = τ_p, and τ_e = τ_p.

### Neutral and ion balance (eqs. 2.18, 2.26–2.28, 2.32–2.34)

- γ_n^A = 1 − (V_p − V_n^A)/V_V.
- Use dn_H^0/dt and dn_H^{1+}/dt exactly as §4.1, with Γ_in = V_p Y_H^H(t) n_H^{1+}/τ_p and Y_H^H(t) = c1 − c2(1 − e^{−t/c3}).
- **Keep the CX term negative in the atom equation.**
- Impurity charge states as in §4.2, with Γ_{I,in}^0 = V_p Σ Y_A^I n_A^{z+}/τ_A.
- If V_p(t) is prescribed, add −(n/V_p) dV_p/dt to every ion equation ([K22] eq. 8).

### Neutral penetration

V_n^A = 2πR0(πκa² − πκ(a − λ_A)²) for λ_A ≤ a, otherwise V_p.
- The papers give no λ_A formula. My suggestion: λ_A = v_A/(n_e S_iz,A), with v_A at room temperature, or Franck–Condon speeds for H. This is a modelling choice to document.

### Initial state

- n_H^0(0) = 2p(Pa)/(T_n(eV) × 1.6×10⁻¹⁹) ([K22] eq. 18). For 10 mPa H₂ this gives 4.8×10¹⁸ m⁻³ (my estimate).
- γ(0) = 2×10⁻³ T_e(0)^{1.5}: 0.2 % at 1 eV, 1 % at 3 eV.
- T_i(0) = 0.026–0.03 eV.

### Handover diagnostics available in the papers

- H ionization degree near 1.
- O⁵⁺ (or higher) becomes dominant ([K26]).
- P_oh > P_iz + P_rad with dT_e/dt > 0.
- I_p > I_ref, where L_f grows by e per I_ref.

### GOLEM-specific values that must be estimated (my estimates or open questions)

| Quantity | Value or approach |
|---|---|
| R0, a, κ | R0 = 0.40 m, a = 0.085 m (limiter), κ = 1 |
| V_p (plasma volume) | 2π²R0a² ≈ 0.057 m³; keep fixed, or let it grow from closed-surface formation |
| V_V (vessel volume) | ≈ 2π²R0·(0.1)² ≈ 0.079 m³, using the liner radius |
| B_⊥ | Vertical stray field from the iron-core transformer, plus liner/chamber current, plus TF misalignment, at the plasma centre. Must come from vacuum-shot magnetics. The [K12] formula μ0 I/(π l) assumes a localized ring away from the plasma and does **not** carry over to a concentric liner. [K26] uses B_⊥ = 1 mT as a "good null" reference, giving L_f(0) ≈ 0.25·0.085·0.4/0.001 ≈ 8.5 m |
| I_ref | [K12]-style: about 3 × the peak vessel/liner current, i.e. ~3·U_l/R_v. Alternative: the current at which B_p(a) = μ0 I_p/(2πa) exceeds B_⊥ (≈ 0.43 kA per mT). Both are estimates; fit to data |
| R_v, L_v, M | Liner/chamber toroidal resistance and inductances. Calibrate from vacuum shots (U_l vs chamber current), as [K26] calibrated resistivities against flux loops |
| Wall source | GOLEM has a stainless-steel liner, so follow the [K26] metal-wall approach: no chemical sputtering, Y_O^O = 1, Y_C^C = 0, plus an initial O inventory (0.1 % default; 2 % reproduced failures at VEST, also stainless). Add C only with Y_H^C ≈ 0.01–0.03 if deposits are suspected |
| c1, c2, c3 (H recycling) | Wall-state parameters; [K12] JET fit was 1.1, 0.09, 0.1 s; [K22] used Y = 1 |
| Prefill p | GOLEM gauge reading × a p0 coefficient (0.1–1.35 across machines in [K26]); fit per session |
| Atomic data | ADAS H (or D) SCD, ACD, PLT, PRB, CCD, and O (and C) data at T_e = 1–100 eV |
| Success threshold | [K26]'s "few tens of kA" does not apply. GOLEM needs its own I_p rise criterion (I_p ≤ 10 kA) |
