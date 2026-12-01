# Breakdown, burn-through and small-tokamak start-up: verified extracts from six PDFs

Research note, 2026-12-01. Source PDFs are in `docs/research/pdfs/`.

How to read the marks:
- **(read from page image, PDF p. N)**: I rendered that page at 130 dpi (or zoomed higher) and read the equation, number or figure from the image. PDF page numbers count from the first page of the file, not the journal page.
- **(text)**: prose read from `pdftotext` output. I did not use it for equations or exponents.
- **(my estimate)**: my own arithmetic for GOLEM. No paper states it.

Units: 1 torr = 133.3 Pa, so 10 mPa = 7.5×10⁻⁵ torr. For H₂ at 293 K, the atom density is N_H = 2p/(k_B T) = 4.9×10¹⁸ m⁻³ at 10 mPa.

---

## 0. The six documents

| File | Paper | Machine | Content |
|---|---|---|---|
| Lloyd_1991_Nucl._Fusion_31_2031.pdf | B. Lloyd, G.L. Jackson, T.S. Taylor, E.A. Lazarus, T.C. Luce, R. Prater, "Low voltage Ohmic and electron cyclotron heating assisted startup in DIII-D", Nucl. Fusion 31 (1991) 2031–2053 | DIII-D (R0 1.67 m, a 0.67 m, D₂) | Experiments and a 0D Townsend avalanche model with connection length |
| Valovi%C4%8D_1987_Nucl._Fusion_27_599.pdf | M. Valovič, "Convective losses during current initiation in tokamaks", Nucl. Fusion 27 (1987) 599–603 (Letter) | CASTOR, i.e. the GOLEM vessel | Measured E×B convective losses caused by stray B⊥ during the avalanche |
| BF01604256.pdf | A. Raicu, Th. Ionescu-Bujor, A. Pantea, V. Valeanu, J. Badalec, K. Jakubka, V. Kopecký, J. Stöckel, M. Valovič, F. Žáček, "The thermal ionization phase during the plasma formation in TM-1-MH tokamak", Czech. J. Phys. B 37 (1987) 850–861 | TM-1-MH (later CASTOR, now GOLEM) | Phases of start-up, a thermal-ionization model, T_e during burn-through |
| Operational_Domain_in_Hydrogen_Plasmas_on_the_GOLE.pdf | **V. Svoboda**, M. Zhekova, M. Dimitrova, P. Marinova, A. Podolník, J. Stöckel, "Operational Domain in Hydrogen Plasmas on the GOLEM Tokamak", J. Fusion Energy 38 (2019) 253–261, doi:10.1007/s10894-019-00215-7 | GOLEM, H₂ | p–U_CD scans in a "dirty" and a "clean" vessel: breakdown, duration, U_loop, I_p, T_e, HXR |
| VANT-TS-2021-4-92-110.pdf | G.A. Sarancha, A.S. Drozd, I.A. Emekeev, S.A. Ganin, D. Kropáčková, I.S. Kudashev, V.V. Kulagin, M. Lauerová, A.V. Melnikov, N.S. Sergeev, O.D. Krokhalev, J. Stöckel, V. Svoboda, "Hydrogen and helium discharges in the GOLEM tokamak", VANT Ser. Thermonuclear Fusion 44(4) (2021) 92–110, doi:10.21517/0202-3822-2021-44-4-92-110 | GOLEM, H₂ and He | Breakdown voltage against pressure, duration, I_p, T_e(0), edge T_e, position, flux consumption, MHD termination. **The body is in English**; only the title and abstract are repeated in Russian, so no translation was needed |
| 06749096.pdf | **Identified:** F. Maviglia, R. Albanese, M. de Magistris, P.J. Lomas, S. Minucci, F.G. Rimini, A.C.C. Sips, P.C. de Vries, "Electromagnetic Models of Plasma Breakdown in the JET Tokamak", IEEE Trans. Magn. 50(2) (2014) 7023204, doi:10.1109/TMAG.2013.2282351 (read from page image, PDF p. 1) | JET | Eddy-current and iron-core field model, field-line tracing of L_c, maps of L_c/λ_i |

---

## 1. Lloyd et al. 1991 (DIII-D)

### 1.1 Avalanche model (Section 9; read from page images, PDF pp. 17–21)

- Electron balance: dn_e/dt = n_e(τ_ion⁻¹ − τ_loss⁻¹) (eq. 17), so n_e = n_e0 exp[(τ_ion⁻¹ − τ_loss⁻¹)t] (eq. 18).
- **Townsend coefficient for D₂** (eq. 19): α = A p exp(−Bp/E), with **A = 510 m⁻¹ torr⁻¹** and **B = 1.25×10⁴ V m⁻¹ torr⁻¹** (p in torr, E in V/m). The fit is stated as valid for E/p ≈ 2×10³–6×10⁴ V m⁻¹ torr⁻¹. Hydrogen data up to E/p = 10⁵ agree within 2 % for E/p ≥ 200. In SI units: A = 3.825 m⁻¹ Pa⁻¹, B = 93.76 V m⁻¹ Pa⁻¹.
- **Drift velocity** (eq. 20): v_De [m/s] = η E[V/m]/p[torr], with **η = 43**. This value is the hydrogen value, taken for D₂ and used for E/p ≤ 2×10⁴ V m⁻¹ torr⁻¹.
- Ionisation rate (eq. 21): τ_ion⁻¹ = v_De α = 43(E/p) × 510 p exp(−1.25×10⁴ p/E).
- Curvature and ∇B drift loss (eqs. 22–23): v_drift = (½v⊥² + v∥²)/(R ω_ce), which gives **τ_drift ≈ 0.44 b R B_φ / T_e[eV]**, where b is the vertical minor radius. For DIII-D (T_e 5–10 eV, b ~ 1 m, B_φ = 2 T) this gives τ_drift ~ 150 ms, which is negligible (eq. 24).
- **Direct parallel loss** (eq. 25): τ_direct ~ L/v_De ~ (a_eff B_φ/B⊥)/v_De. Here **L ≈ a_eff B_φ/B⊥ is the connection length**, and a_eff is the distance to the wall along the direction of B⊥. There is **no 0.25 prefactor**. Over E/p = 3.4×10³–10⁵ this gives τ_direct ≈ 13.7–0.5 ms (eq. 26), so τ_loss ≈ τ_direct ≈ L/v_De (eq. 27).
- **Minimum breakdown field** (eq. 28), from the condition α⁻¹ = L:
  **E_min [V/m] = 1.25×10⁴ p[torr] / ln(510 p[torr] L[m])**.
  In SI units this is E_min = 93.76 p[Pa]/ln(3.825 p[Pa] L). This confirms the DYON E_T formula and the vaft-code formula quoted in burnthrough-startup.md.
- **Breakdown time** (eqs. 29–30): n_e = n_e0 exp[v_De(α − 1/L)t] and **τ_bd = ln(n_bd/n_e0) / [v_De(α − 1/L)]**.
  - End of breakdown is set at n_bd = n_D/2 ≈ 3.2×10²² p[torr] m⁻³. Lloyd argues T_e has its minimum at γ = 0.5, where Dα peaks.
  - ln(n_bd/n_e0) = 41 was used throughout. That value corresponds to n_e0 = 1 m⁻³.
  - Papoular's start of the "Coulomb phase" is γ/(1−γ) ≈ 5×10⁻³ T_e^{3/2} (eq. 31), which gives γ < 15 % for T_e ≤ 10 eV.
- Current density at the end of breakdown (eqs. 32–33): j = (n_D/2) e (43 E/p), so **j [A/m²] ≈ 2.2×10⁵ E [V/m]**. The text prints the unit as "A/m", but 66 kA/m² at 0.3 V/m confirms A/m².
- **Runaway regime** (eqs. 34–42):
  - Minimum free path in H₂: λ_min [m] ≈ 2×10⁻⁴/p[torr].
  - Runaway threshold: E λ_min > 4–5 eV, i.e. **E/p > (2–2.5)×10⁴ V m⁻¹ torr⁻¹** (eq. 36). Equivalently E > (6.2–7.8)×10⁻¹⁹ n_m (eq. 37); Gurevich gives E > 7×10⁻¹⁹ n_m (eq. 38), with n_m the molecular density in m⁻³.
  - In this regime the loss time is free acceleration over L: τ_loss = (2Lm/eE)^{1/2} (eq. 39). The ionisation rate is τ_ion⁻¹ = α(eEL/2m)^{1/2} (eq. 40).
  - So **τ_bd = ln(n_bd/n_e0) / [(eEL/2m)^{1/2}(α − 1/L)]** (eq. 42).
  - Drift loss of free-accelerated electrons (eq. 45): τ_drift ≈ [3Rω_ce b/(eE/m)²]^{1/3}. This is 52 ms for DIII-D, against τ_loss = 9.5 ms.

### 1.2 Fitted connection lengths and windows (read from page images, PDF pp. 18–21)

- Field-line tracing with B⊥ ~ 10 G (1 mT), B_φ = 2 T and a_eff ~ 1 m gives L ~ 2000 m.
- The high-pressure data fit **L ≈ 500 m** (500 ≤ L ≤ 1000 m from Fig. 27). The low-pressure runaway-regime data give **L ≲ 500 m** (Fig. 28).
- Lloyd explains the factor of 2 or more by noting that the 0D L "determines a confinement time for all electrons": electrons born off-axis see shorter L. **The ratio L_fit/L_trace ≈ 500/2000 = 0.25 matches the 0.25 prefactor used later in DYON (L_f = 0.25 a B_φ/B_z).** Lloyd 1991 itself does not write that prefactor; this link is my interpretation.
- E at R0 − a/2 (not at R0) gives agreement with the data: E = 0.38 V/m for 0.3 V/m at R0, and 0.63 V/m for 0.5 V/m. Ohmic breakdown starts at low major radius, where E is largest, **not at the field null**.
- **Pressure window**: "The upper limit is virtually independent of the value of L" (text p. 2049) but depends strongly on E. The lower limit depends strongly on L and only weakly on E. High-p failure comes from high collisionality; low-p failure comes from too few ionising collisions within L.
- From Fig. 25 (read from page image, PDF p. 18): E_min curves for L = 100 to 3000 m have their minima at p ≈ 10⁻⁵–10⁻⁴ torr. The minimum of eq. 28 lies at p* = e/(A L) with E_min(p*) = B p*. In SI units: **p* = 0.711/L [Pa·m]**.

### 1.3 Experimental numbers (text, Section 3 and 6–7; figure 25–28 values from page images)

- Conventional Ohmic start-up uses V_loop ~10 V (E ≈ 0.95 V/m at R0); 5 V is reliable. The lowest Ohmic breakdown was at **E ≈ 0.25 V/m**, with τ_bd = 35–40 ms. No breakdown was obtained at 0.2 V/m. **E ≈ 0.4–0.5 V/m was needed for "high reliability"**.
- At E = 0.3 V/m, τ_bd rises to ~80 ms at 6.6×10⁻⁵ torr, and there was **no breakdown at 9×10⁻⁵ torr**. At E = 0.5 V/m, breakdown is delayed below 1×10⁻⁵ torr.
- ECH start-up works down to E ≈ 0.15 V/m and is always prompt (Dα peak 7–8 ms after RF turn-on).
- **Stray fields** (read from page image, PDF p. 15):
  - The JET reliability criterion, **E B_φ/B⊥ > 10³ V/m (eq. 15)**, cited to Tanga et al. (JET), "is consistent with observations in DIII-D".
  - Ohmic breakdown worked with B_z up to ~20 G at R0 and failed with B_z ~ −(35–40) G.
  - ECH start-up worked with B⊥ > 50 G over most of the cross-section. The paper does not state an ECH threshold of 100 V/m: E B_φ/B⊥ = 0.3×2/5×10⁻³ = 120 V/m is my arithmetic.
  - At B⊥ ~ 75 G, ECH breakdown was prompt and I_p reached 25–30 kA, but **start-up then failed** because of equilibrium and position problems.
  - A positive vertical pre-bias caused the current channel to move outward and become vertically unstable (local X-points). Stray fields therefore act on two things: (i) avalanche connection length and (ii) early equilibrium.
- **Vessel current**: even at 3 V the vessel carries ~20 kA (toroidal resistance 0.16 mΩ). Optimum pre-bias is |B_z| ≲ 5 G at the vessel axis.
- **Burn-through**: no quantitative burn-through criterion or power balance appears in this paper.
  - The only burn-through content is P_rad ~ n_e n_I L(T_e) with L(T_e) peaking below 100 eV (read from page image, PDF p. 3).
  - Spectroscopy shows "burn-through from O²⁺ to O⁵⁺ occurs as I_p increases from ~5–10 kA to ~100–120 kA" (text p. 2036, paraphrase). The burn-through power-balance equations are in Lloyd, Carolan and Warrick 1996, which is not among these PDFs.
- **Impurities**: ECH start-up gave a more central breakdown but **no reduction of radiated power or impurity production**. Radiated power was the same at high and low error field.
- **Runaways**: low-voltage Ohmic start-up still produced significant HXR even at the highest pressure that worked. Lloyd links this to long breakdown delays.

### 1.4 What this means for GOLEM (my estimates, using eqs. 28, 30, 36–42)

- **GOLEM's breakdown lies in Lloyd's runaway regime.**
  - At 10 mPa (7.5×10⁻⁵ torr), the threshold E/p = (2–2.5)×10⁴ V m⁻¹ torr⁻¹ corresponds to E = 1.5–1.9 V/m (Gurevich: 1.7 V/m).
  - At 15 mPa it is 2.2–2.8 V/m; at 20 mPa, 3.0–3.8 V/m.
  - GOLEM breakdown fields of 2.5–4.5 V/m (§4) therefore exceed the threshold at p ≲ 15–20 mPa. **Eq. 42 (free acceleration) is the appropriate τ_bd, not eq. 30 (drift velocity)**, below about 15 mPa.
- **E_min from eq. 28 with L = 60 m**: 3.4 V/m at 5 mPa, 1.2 V/m at 8 mPa, 1.1 V/m at 10–15 mPa, 1.2 V/m at 20 mPa, 1.5 V/m at 30 mPa. No breakdown is possible below p = 1/(A L) = 4.4 mPa.
  - With L = 40 m: 3.7 V/m at 8 mPa, 2.2 V/m at 10 mPa, and none below 6.5 mPa.
  - With L = 100 m: 0.7 V/m at 5–15 mPa.
- **The position of the Paschen minimum depends only on L**: p* = 0.711/L [Pa·m]. GOLEM's measured minima at p* ≈ 10 mPa (Svoboda 2019 fit) and ≈ 14 mPa (Sarancha 2021 hydrogen fit) give **L ≈ 50–70 m**. This supports the model's L_c ≈ 60 m independently of the absolute E level, which on GOLEM is set by the voltage ramp rather than by the threshold (§4.2).
- **τ_bd from eq. 42** (E = 3 V/m, ln(n_bd/n_e0) = 20 for an electron-gun seed): about 0.7 ms at 8 mPa, 0.44 ms at 10 mPa, 0.26 ms at 15 mPa and 0.21 ms at 20 mPa for L = 60 m. With L = 40 m it is about 2 ms at 10 mPa and has no solution at 8 mPa. **τ_bd near the low-pressure edge is therefore very sensitive to L.**
- **Curvature drift at GOLEM's low B_t at breakdown** (eq. 23, b = 0.085 m, R = 0.4 m, T_e 5–10 eV): τ_drift ≈ 75–150 µs at B_t = 0.05 T and 150–300 µs at 0.1 T. τ_direct = L/v_De ≈ 60 m / 1.7×10⁶ m/s ≈ 35 µs is still shorter, but **drift losses are not negligible at GOLEM** as they are in DIII-D.
- **Figure of merit (eq. 15)** with B_t at breakdown (~0.05–0.1 T, §4–5) instead of the flat-top 0.4 T:
  - E = 3 V/m, B_t = 0.095 T, B⊥ = 0.2 mT gives 1.4×10³ V/m;
  - B⊥ = 1 mT gives 285 V/m;
  - E = 2.5 V/m, B_t = 0.05 T, B⊥ = 0.2 mT gives 625 V/m.
  - So GOLEM sits **near or below the 10³ V/m reliability line**. It relies on electron-gun pre-ionisation.

---

## 2. Valovič 1987 (CASTOR, i.e. the GOLEM vessel)

**What it models**: the loss mechanism during the avalanche, before a rotational transform forms. It is an experimental letter with a semi-quantitative interpretation. It is not a start-up code and contains no burn-through.

### 2.1 Set-up (text p. 599, PDF p. 2)

- R0 = 0.4 m; stainless-steel liner of radius 0.1 m; a = 85 mm set by four Mo limiters; copper shell; **iron-core transformer**; **electron-gun pre-ionisation**.
- H atom fill density n = 2.5×10¹⁹ m⁻³, i.e. about 52 mPa of H₂ (my conversion). B_T = 1.3 T. dU_L/dt = 8×10⁴ V/s.
- External B_H and B_V were scanned over 0–2.5 mT; the field is 30 % inhomogeneous across the cross-section.

### 2.2 Results (read from page images, PDF pp. 3–6)

- U_B is lowest at **B_H^OPT = 0.63 mT and B_V^OPT = −0.73 mT**. These compensate the sum of the fields from the primary current, the liner and plasma currents, and images in the iron core and copper shell. With B⊥ defined as (B_H, B_V) − (B_H^OPT, B_V^OPT), **U_B rises from 20 V to 36 V as |B⊥| goes from 0 to 2 mT**, i.e. E = 8–14 V/m.
- During the avalanche (lossless parameters for U_B = 20–36 V): v_D = (0.9–1.3)×10⁶ m/s, T_e ≈ 10 eV and lossless growth rate β = (0.95–1.5)×10⁵ s⁻¹.
- I_p rises exponentially over three decades, from the 0.1 A detection level to **I_B ≈ 400 A**. I_B depends only weakly on |B⊥|. The corresponding density is n_B = I_B/(eπa²v_D) ≈ 2×10¹⁷ m⁻³.
- **Loss ratio** λ = 1 − γ/β, where γ = d ln I_p/dt, is proportional to |B⊥| and exceeds 0.5. Read from Fig. 2: λ ≈ 0–30 % at |B⊥| < 0.5 mT, ≈ 30–60 % at about 1 mT, and up to about 85 % at 1.5–2 mT. Scatter is large.
- At the end of the avalanche the electrons have a non-Maxwellian distribution with about 40 eV longitudinal energy. **0.3 ms later they are Maxwellian at 15 eV.**
- **Polarisation field** (eq. 1): E⊥ ≈ −5×10⁶ B⊥ (V/m, T), "strongly suprathermal": eE⊥a ≈ 60 T_e at 1 mT.
  - The upper limit from v_D,∥ = 0 is eq. 2: E⊥ = −E B_T B⊥/|B⊥|². The measured value is **half of that** (E⊥ = 5000 V/m at B⊥ = 1 mT).
  - Drifts: toroidal drift T_e/(eB_TR0) ≈ 20 m/s; field-line projection v⊥ = v_D B⊥/B_T ≈ 1000 m/s, which dominates.
  - Transverse current I⊥ = 2πR0·2a·e n_B v⊥ ≈ 16 A. It must close through the limiter shadow or the liner; photoemission and ion acceleration are proposed.
  - For |B⊥| ≲ 0.5 mT, B⊥ and E⊥ are strongly inhomogeneous, and the simple picture does not hold.
- **Loss time** (PDF p. 6, zoomed image): printed as **τ ≈ B⊥a/E ≈ 2×10⁻⁵ s for B⊥ = 1 mT**. The subscript of E in the denominator is not legible in the scan.
  - Physically, an E⊥×B_T drift over a with E⊥ = ½E B_T/B⊥ gives τ = aB_T/E⊥ = 2aB⊥/E_tor = 12–21 µs for E = 8–14 V/m. This matches 2×10⁻⁵ s.
  - It also matches (λβ)⁻¹ ≈ 2×10⁻⁵ s measured from the growth rate, and is **700× shorter than the Bohm time**.
  - The Siusko 2021 form τ_loss ≈ a B⊥/E_tor (quoted in burnthrough-startup.md and small-tokamaks.md) agrees with this within the factor of 2.
- **Eccentric breakdown**: for |B⊥| ≳ 1 mT the current channel forms displaced by about 0.4a, in the direction of the E×B drift. At B⊥ = 0 it forms near the centre. Fig. 5 shows ΔR and Δz traces of up to ±2–4 cm within the first 1 ms.
- Recommendation in the paper: stray fields cannot be compensated everywhere at once. The best configuration has B⊥ pointing in different directions in different parts of the cross-section.

### 2.3 Relevance to GOLEM (my estimates)

- Valovič's loss time does not depend on B_T: **τ_V ≈ 2aB⊥/E**. At GOLEM breakdown (E = 2–4 V/m):
  - B⊥ = 0.1 mT: 4–9 µs;
  - 0.2 mT: 8–17 µs;
  - 1 mT: 42–85 µs.
- As an equivalent loss length, L_conv = v_D τ_V = 2aB⊥ v_D/E ≈ 2aB⊥·43/p[torr]. At 10 mPa this is ≈ 9.7×10⁴ B⊥[T] m, i.e. 20 m at 0.2 mT and 58 m at 0.6 mT.
- It **scales as 1/p**. The parallel connection length aB_t/B⊥ does not.
- Ratio of the two loss channels: L∥/L_conv = B_t E/(2B⊥² v_D) ≈ 2 at B_t = 0.1 T, E = 3 V/m, B⊥ = 0.2 mT. The two are comparable at GOLEM; convection wins at larger B⊥.
- **A model with only L_c = a B_t/B⊥ misses a pressure-dependent loss** that strengthens at low p. This is a candidate for the unreproduced breakdown failures below 9 mPa.

---

## 3. Raicu et al. 1987, TM-1-MH thermal ionisation phase (GOLEM's predecessor)

### 3.1 Conditions (text pp. 851–852; Fig. 1 read from page image, PDF p. 2)

- B_T = 1.3 T. I_p in the quasi-stationary phase is 14 kA, reached about 2 ms after the OH battery switch-on. Constant B_vert = 0.5×10⁻³ T and B_hor ≈ 1×10⁻³ T.
- H₂ fill: **A = 2.4×10⁻² Pa, B = 2.8×10⁻² Pa, C = 3.3×10⁻² Pa** (24–33 mPa, the same order as GOLEM).
- Diagnostics: 4 mm interferometer, Hβ monochromator, loop voltage outside the copper shell, total and liner currents (I_L = U_L/R_L).

### 3.2 Phases and durations

- **Avalanche** (text p. 850): from battery switch-on until **150–350 µs** later. The distribution is non-Maxwellian, so particles are described by a drift velocity. n_e and I_p grow exponentially from the pre-ionisation level, and the ionisation degree reaches "a few per cent" by the end.
  - Losses come from B⊥-driven polarisation and E⊥×B_T convection (E⊥ ≲ 6 kV/m). The model gives **τ_p ≈ 20 µs**, close to experiment (read from page image, PDF p. 2).
- **Transition criteria** (read from page images, PDF pp. 4–5):
  - **Confinement switches on when ⟨B_φ⟩ ≳ ⟨B⊥⟩** (eq. 1). This gives n_e^crit ≈ (1–2)×10¹⁷ m⁻³ when ⟨B⊥⟩ = 10⁻⁴ B_T is taken as the minimum realistic stray field.
  - The transformer acts as a voltage source during the avalanche. It switches to current-source behaviour (OH battery effectively short-circuited) when the plasma plus liner resistance falls to the referred battery impedance, at **n_e ≈ 5×10¹⁷ m⁻³**. A **sharp drop of U_L** marks this, at about the avalanche-to-TIP transition.
  - Maxwellisation: σ_ea ≈ 10⁻²⁰ m² below 100 eV; σ_ei = 2.4×10⁻¹⁷ ε⁻² m² (lnΛ = 11). At a bulk energy of 10 eV, electron-ion collisions dominate for **n_e/n_a ≳ 4 %**, reached at 0.4 ms. (Text extraction garbles this as "470".)
  - Bulk Maxwellian requires E < E_Dreicer = (n_e/ε)×10⁻¹⁶ lnΛ. This holds after 0.5 ms (E = 5 V/m against E_cr = 10 V/m) and up to at least 0.9 ms.
  - In case A, E/N = (22 ÷ 4)×10⁻¹⁹ V m² during 0.3–0.5 ms, above the critical (E/N)_cr = 3×10⁻¹⁹ V m² for a strongly asymmetric distribution. Fast electrons (> 1 keV) escape collisional capture. In case C, (E/N)_max = 8×10⁻¹⁹ V m².
- **Thermal ionisation phase (TIP)**: starts when Hβ and n_e become measurable and ends at maximum n_e. The ionisation degree reaches nearly 100 %. Readings from Fig. 1, case A (read from page image, PDF p. 2; axes 0–1 ms):
  - U_L peaks at about 75 V at 0.28 ms, falls to about 15 V by about 0.45 ms, stays near 15 V to 0.6 ms, and reaches about 10 V at 0.8 ms and about 8.5 V at 1 ms.
  - The marked time range of interest is about 0.38–0.8 ms.
  - Total current is about 2 kA at 0.3 ms, about 8 kA at 0.8 ms and about 9.7 kA at 1 ms.
  - Liner current peaks at about 2 kA near 0.3 ms and decays to about 0.3 kA by 0.6 ms.
  - Plasma current starts at about 0.3 ms and reaches about 5.5 kA at 0.6 ms.
  - n̄_e: ≈0.05×10¹⁹ at 0.4 ms, 0.5×10¹⁹ at 0.6 ms, peak ≈0.9×10¹⁹ m⁻³ at about 0.8 ms.
  - Hβ peaks at about 0.58 ms.
  - **So the TIP lasts about 0.4–0.5 ms in case A.** Fig. 3 (PDF p. 9): the n_e peak comes earlier at higher fill: A ≈ 0.95×10¹⁹ at about 0.78 ms; B ≈ 1.2×10¹⁹ at about 0.58 ms; C ≈ 1.4×10¹⁹ or more by about 0.47 ms.

### 3.3 Model (read from page images, PDF pp. 6–8)

- Pure atomic H, uniform plasma, no recombination:
  - dn_e/dt = S_i(T_e) n_H n_e − n_e/τ_p (2a)
  - dn_H/dt = −S_i(T_e) n_H n_e + R n_e/τ_p (2b)
- Coronal Hβ intensity (eq. 3): I₄₂ = [A₄₂/ΣA₄ᵢ] Q₁₄(T_e) n_H n_e. Then ṅ_e/I₄₂ ≈ (S_i/Q₁₄)(1 − τ_i/τ_p) (eq. 4). The measured ratio is constant in time, so **τ_i ≪ τ_p during the TIP**.
- Rate fits:
  - **S_i(T_e) = 5.6×10⁻¹⁸ T_e³ m³/s for T_e ∈ (5, 10) eV** (eq. 5, after Papoular);
  - Q₁₄ ≈ 2.9×10⁻¹⁹ T_e³ m³/s for T_e ∈ (3, 8) eV (eq. 6).
- With no losses and constant T_e (eq. 7, N = n_H + n_e): logistic solution n_e(t) = N/[1 + (N/n_e(0)) exp(−N S_i t)] (eq. 8). This gives:
  - t_M = ln(N/n_e(0))/(N S_i) (eq. 10);
  - ṅ_max = ¼ S_i N² (eq. 11);
  - half-width **Δt = 3.52/(N S_i)** (eq. 12);
  - **S_i = 1.76/(Δt n_M)** with n_M = N/2 (eq. 13).
- **Table 1, T_e during the TIP (read from page image, PDF p. 9):**

  | Case | p (Pa) | T_e from eq. 13 (eV) | T_e from interferometer (eV) |
  |---|---|---|---|
  | A | 2.4×10⁻² | 7.1 | 7.0 |
  | B | 2.8×10⁻² | 6.4 | 6.9 |
  | C | 3.3×10⁻² | 6.1 | 6.6 |

- Dissociation check (Fig. 4, PDF p. 10): at T_e = 6 eV and 5 % initial ionisation, **H₂ is practically dissociated after about 0.1 ms**. The reactions included are H₂+e→H+H+e, H₂+e→H₂⁺+2e, H₂⁺+e→H+H⁺+e and H+e→H⁺+2e.
- Spitzer-conductivity T_e with Z_eff = 1 (Fig. 5, PDF p. 10) rises from about 10–20 eV at 0.35–0.45 ms to about 25–30 eV at 0.7 ms. That is **3–4× above the spectroscopic 6–7 eV**. The gap shrinks as E/N falls from case A to C. The authors attribute it to **runaway electrons, which carry current but do not affect ionisation**.
- Conclusions: T_e is roughly constant at about 6–7 eV through the TIP; runaways affect I_p and U_L but not ionisation; hydrogen is dissociated during most of the TIP.
- **Not in the paper**: no impurity radiation measurement, no Z_eff, no T_i, no particle confinement number at the end of the TIP (deferred to a 1983 report).

### 3.4 Transfer to GOLEM (my estimates)

- Logistic half-width Δt = 3.52/(N S_i) for GOLEM fills: at 10 mPa, 0.59 ms at T_e = 6 eV, 0.37 ms at 7 eV and 0.13 ms at 10 eV. At 8 mPa: 0.74, 0.46 and 0.16 ms. **The ionisation phase on GOLEM should take 0.1–0.7 ms**, and is strongly T_e-dependent (∝ T_e⁻³).
- **Spitzer T_e during start-up is biased high by runaways.** Do not fit T_e or Z_eff to U_loop/I_p in the first ~1 ms.
- The ⟨B_φ⟩ ≳ ⟨B⊥⟩ switch and the transformer voltage-to-current transition with its U_L drop are the two observable markers of the end of the avalanche. They match Svoboda 2019 and Sarancha 2021 (§4, §5).

---

## 4. Svoboda et al. 2019, GOLEM operational domain in H₂

### 4.1 Set-up (text)

- R0 = 0.4 m, b = 0.1 m, Mo limiter a = 0.085 m. Base pressure about 0.1 mPa.
- **"Dirty"** session: operation right after pump-down; the wall is covered mainly by adsorbed water. **"Clean"** session: inductive heating up to about 200 °C for 60 min, then He glow discharge (1 Pa, 20 min, 0.5 A).
- Fixed: U_B = 1100 V (B_t,max = 0.45 T at t = 25 ms, sinusoidal); T_CD delay = 0 ms; H₂; electron-gun pre-ionisation on.
- Scanned: **p = 10–30 mPa and U_CD = 250–600 V**, about 90 shots in total. The plotted points span about 5–33 mPa and U_CD 300–600 V.
- The interferometer failed (fringe jumps); a rough estimate gives n̄_e ≈ (1.8–3.8)×10¹⁸ m⁻³.
- Capacitor banks (Fig. 1, read from page image, PDF p. 3): C_B = 23 mF, C_CD = 11.3 mF.
- **No position control**: bolometry shows the emissivity moving upward and the column shrinking during the shot. This is not included in the analysis.

### 4.2 Breakdown (read from page images, PDF pp. 4–5)

- **Fig. 4 (#27661)**: loop voltage applied at t = 5 ms. **Avalanche phase 2.3 ms**. Vessel current peaks at about 780–800 A at about 7.3 ms. Vessel time constant **τ_vessel = 0.11 ms**. Plasma current then rises to about 500 A by 8.6 ms.
- **Transition to confinement at I_p ≈ 30–40 A and B_t ≈ 95 mT** (text). At breakdown, B_t is therefore about 0.1 T, not the flat-top 0.3–0.5 T.
- **Fig. 5, left (breakdown time t_b, absolute, U_CD trigger at 5 ms):**
  - t_b = 6.0–7.5 ms, i.e. 1.0–2.5 ms after the trigger.
  - The latest breakdown (about 7.2–7.5 ms) is at the lowest U_CD (300–350 V). The earliest (about 6.0–6.3 ms) is at U_CD ≥ 450 V.
- **Fig. 5, right (U_b):**
  - From about 6 V (U_CD 300–350 V, p ≈ 10–15 mPa) to about 12–13 V (U_CD 550–600 V).
  - U_b **rises with U_CD** and slightly with p.
  - **Clean and dirty do not differ**: "impurities don't play any role" (text p. 261) in breakdown.
- **Fig. 6 (Paschen plot, E_BD = U_bd/2πR):**
  - Data span E_BD ≈ 2.5–4.5 V/m for p ≈ 7–33 mPa.
  - Fit: **E = Bp/[ln(Apd) − C], A = 0.9 m⁻¹ mPa⁻¹, B = 0.3 V m⁻¹ mPa⁻¹, C = ln[ln(1 + 1/γ)] = 1.2, so γ ≈ 0.037** (read from page image, PDF p. 4).
  - The paper does not define d. The fitted curve's minimum is about 3.0 V/m at about 10–11 mPa, which requires d ≈ 1 m (my check). The fit gives E_bd = 4.9 V/m at 5 mPa, 3.7 at 6, 3.1 at 8, 3.0 at 10, 3.2 at 15, 3.55 at 20 and 4.3 V/m at 30 mPa. It diverges at p = e^C/(0.9 d) ≈ 3.7 mPa.
  - "ITER limit" is drawn at about 0.3 V/m. The authors say GOLEM's E_bd is about 10× higher because of stray B⊥ from (i) imprecise positioning of the TF coils and (ii) the vessel current during the avalanche, with no compensation coils used.
- **Interpretation (my estimate):**
  - B_fit = 0.3 V m⁻¹ mPa⁻¹ is 3.2× Lloyd's B (0.094 V m⁻¹ mPa⁻¹ in SI). So the measured U_bd is **not** the Townsend threshold. It is the peak of U_loop on a rising capacitor-driven ramp, reached when the avalanche (1–2.5 ms) completes. This explains why U_b rises with U_CD, i.e. with ramp rate.
  - The minimum location p* ≈ 10 mPa, and the asymptote at 3.7 mPa (L = 1/(A_Lloyd p) = 71 m), both point to **L ≈ 60–70 m**.

### 4.3 Discharge performance, clean against dirty (read from page images, PDF pp. 5–8)

- **Fig. 7, duration:**
  - Clean: about 18–19.5 ms, nearly flat over p ≈ 12–33 mPa.
  - Dirty: about 10–11 ms over p ≈ 5–31 mPa, with a few at 8–9 ms near 28 mPa.
  - Text: for p > 13 mPa, clean shots last 2× longer. Duration depends only weakly on p and U_CD.
- **Termination**: transformer flux limit **Φ_MAX = 0.12 Vs**. Discharges end when Φ = ∫U_loop dt reaches about 0.08–0.10 Vs (text prints "0.8–0.1 Vs"; Fig. 8 shows a grey band at 0.08–0.10 Vs).
  - Fig. 8: both shots break down at about 6.4 ms at U_loop ≈ 8.5 V.
  - Clean #27646 runs at U_loop ≈ 4.5–5 V and ends at about 25.5 ms.
  - Dirty #27479 has U_loop rising from 5 to 10 V and ends at about 16 ms.
  - **Dirty shots end early because the higher U_loop (higher Z_eff from impurity influx) uses up the flux sooner. They are not burn-through failures.**
- **Fig. 9, mean values against U_CD (300–600 V), linear trends:**
  - U_loop: clean ≈ 3.7 → 7.0 V; dirty ≈ 6.0 → 9.7 V (300 → 550 V).
  - I_p: clean ≈ 2.4 → 5.6 kA; dirty ≈ 0.9 → 3.3 kA.
- **Fig. 10, mean P_OH**: about 5–10 kW at U_CD ≈ 300–350 V, rising to about 35–40 kW at 550–600 V. It is almost the same in clean and dirty sessions.
- **Fig. 11, mean T_e (Spitzer with trapped-electron correction, from the GOLEM database)**: clean about 40–65 eV, mostly 45–55; dirty about 25–40 eV.
- **Fig. 2 (#27640, 23.5 mPa, U_CD = 400 V)**:
  - U_breakdown ≈ 9 V at about 6.5 ms; U_loop ≈ 4.5–6 V during the plasma;
  - I_p,max ≈ 4.8 kA at about 18 ms; plasma from about 6.6 to 24.8 ms;
  - Spitzer T_e ≈ 40 eV at 10–12 ms and about 50–55 eV at 15–21 ms; P_OH ≈ 20–25 kW.
  - Note: the caption calls this a clean-vessel shot, while the Conclusions list the dirty discharges as "#27640–#27640", and Fig. 9 gives dirty #27454–#27489 and clean #27617–#27673. **The shot ranges are inconsistent within the paper.**
- **Fig. 14 (11.7 mPa, U_CD = 370 V), clean #27658 against dirty #27489:**

  | | Clean | Dirty |
  |---|---|---|
  | Lifetime | 19.5 ms | 9.7 ms |
  | T_e | 58 eV | 26 eV |
  | P_OH | 13.8 kW | 9.2 kW |
  | Breakdown voltage | 7.5 V | 7.1 V |
  | Mean U_loop | 4.3 V | 7.0 V |

- **Runaways**:
  - Free-fall estimate W_max ≈ c∫E_tor dt reaches about 9 MeV by about 25 ms (Fig. 12).
  - HXR integral is highest (4–6×10⁻⁵ a.u.) in clean shots at **low I_p (2.2–3.2 kA)** and drops above I_p ≈ 4 kA (Fig. 13). Dirty shots show little HXR. The authors attribute this to the runaway rate being lower at higher Z_eff.
- **Failure statistics**: **none reported.** The paper shows only successful discharges. There is no failed-breakdown boundary and no failure fraction.

---

## 5. Sarancha et al. 2021 (VANT), GOLEM H₂ and He

### 5.1 Set-up (read from page image, PDF p. 4)

- May 2020, remote operation: **42 H₂ shots (#33064–33105)** and 53 He shots (#33011–33063).
- Vessel baked at up to 200 °C for 60 min, then glow discharge in the working gas (about 1 Pa, 20 min, 0.5 A). Background pressure 0.1 mPa.
- Table 1: U_Bt = 1000 V, B_t = 0.2–0.3 T, U_CD = 500–750 V (H), τ_CD = 1 ms, **p = 10–230 mPa**, electron gun on.
- B_t starts at 1 ms; U_CD fires at 2 ms. **τ_BD ≈ 1–2 ms** after U_CD. At that point U_loop peaks at U_BD and then drops sharply.

### 5.2 Breakdown (read from page image, PDF p. 5)

- Fig. 5 (H #33074, 27 mPa; He #33020, 31.5 mPa; U_CD = 500 V):
  - Loop voltage applied at 2.1 ms. H breakdown at about 3.2 ms (τ_BD ≈ 1.1 ms); He at about 3.6 ms.
  - **U_BD = 10.2–11.8 V; I_BD = 80–100 A.**
  - Stray magnetic fields are stated to be **"in the range of 0.2 mT"**, causing polarisation and convective losses (citing Valovič).
  - **When I_pl ≥ 80–100 A**, the poloidal field matches the stray fields, losses collapse and I_p rises much faster.
  - R_pl ≈ 100 mΩ then becomes comparable with **R_vessel ≈ 10 mΩ**, and U_loop starts to fall.
- Fig. 6, U_BD against p (log axis, U_CD = 400–750 V):
  - Hydrogen fit minimum ≈ 10.3 V at p ≈ 13–14 mPa (≈ 4.1 V/m), about 12.5 V at 8 mPa and about 16 V at about 40 mPa.
  - He minimum ≈ 11.7 V at about 44 mPa.
  - Hydrogen data range 10–15 V.
  - The text says the optimum is "20–50 mPa for both" gases with U_BD 10–13 V, but the hydrogen fit minimum in the figure is at about 14 mPa.
  - Paschen form quoted without fitted values: U_BD = A·2πRp/[ln(2πRp) + B].

### 5.3 Discharge parameters (read from page images, PDF pp. 6–8, 11)

- **Duration (Fig. 7a)**: hydrogen T_dis ≈ 12–15 ms at p ≈ 10–35 mPa, falling to about 10 ms at about 60 mPa and about 8.7 ms at about 70 mPa. He is about 2× shorter (5–8 ms). Optimum for hydrogen: **p_H = 10–35 mPa, U_CD = 500–600 V**. The authors note that "duration depends strongly on the preparation" of the wall.
- **Fig. 7b**: T_dis rises roughly linearly with I_pl,max, from about 5 ms at 1 kA to about 15 ms at 7–8 kA.
- **I_pl,max (Fig. 8)**: hydrogen 5–9 kA over 10–50 mPa, rising with U_CD (about 5–6.5 kA at 500 V, about 7 kA at 600 V, about 8–9 kA at 700–750 V), and decreasing with p. The authors suggest a lower ionisation degree at higher p.
- **P_OH = ⟨U_loop⟩ I_pl,max (Fig. 9a)**: hydrogen about 37–42 kW at 500 V, about 47–55 kW at 600 V, about 65–70 kW at 700 V and about 70–75 kW at 750 V. It hardly depends on p.
- **Position (Figs. 10–12)**: Mirnov coils at b = 0.093 m, effective area 3.8×10⁻³ m². The hydrogen plasma radius a = a_lim − √(Δr² + Δz²) is about **5.8–7.8 cm** over 20–50 mPa (He 4–6.5 cm).
  - Δr moves from a few cm (outward) toward 0, i.e. inward during the shot. The authors attribute this to iron-core attraction.
  - Δz > 0 grows, attributed to a radial stray field from TF-coil misalignment.
- **T_e(0)** (eq. 6, read from page image, PDF p. 8): **T_e(0) = 0.0163 (Z_eff I_pl/(U_loop a²))^{2/3} [eV, m, kA, V]**, with **Z_eff assumed 2.5 for H** and 4 for He, and a reduced for displacement. Hydrogen T_e(0) at I_pl,max ≈ 80–140 eV, mostly 90–115 eV (Fig. 13a).
- **Edge T_e** (ball-pen and Langmuir probe at r = 0.085 m; α = 2.5 for H, 2.0 for He):
  - Hydrogen traces (#33065/67/75, 31–65 mPa, U_CD = 500 V) are about 3–10 eV, mostly 5–8 eV mid-shot (Fig. 14a).
  - T_e(a) at I_pl,max rises with I_p to about 12 eV (Fig. 16).
- **Flux**: Φ_max = 120 mWb design.
  - Hydrogen #33076 ends at Φ ≈ 109 mWb.
  - **About 20–25 % of the flux is consumed before breakdown** (text).
  - Hydrogen shots at U_CD ≤ 500–600 V end at Φ ≈ 100–115 mWb, below the limit. **Their termination is not flux-limited**; it is set by MHD.
- **MHD termination**:
  - Hydrogen shots end with irregular oscillations and current drops when q(a) falls to about 2, as the column shrinks and I_p grows.
  - The authors write that hydrogen duration "exhibits a kind of random nature" (text p. 103).
  - He discharges decay quietly when the flux is exhausted.
  - Coherent magnetic fluctuations appear at about 25 kHz from 8 ms (fluctuation section not extracted further).
- **τ_e scalings** quoted: Neo-Alcator, eq. 9: 1.92×10⁻²¹ R^2.04 a^1.04 n_e. GOLEM wiki fit, eq. 10, as printed: 3×10²² I^0.95 B_t^0.31 P_OH^−1.33 n_e^1.04 (the exponent layout is garbled in the extraction; check before use). The measured hydrogen τ_e is about 1.3× the GOLEM scaling.

---

## 6. Maviglia et al. 2014 (06749096.pdf), identification and relevance

- **Identified** as IEEE Trans. Magn. 50(2) 7023204 (Feb 2014), "Electromagnetic Models of Plasma Breakdown in the JET Tokamak" (read from page image, PDF p. 1).
- Content:
  - (i) Nonlinear 2D-axisymmetric model of the JET **iron core** (with its up-down asymmetry and gap) and **eddy currents**. The E-field map at breakdown agrees with flux loops within 15 %.
  - (ii) Field-line tracing (ode113, Adams–Bashforth–Moulton; error about 1 %) for maps of L_c and L_c/λ_i.
- Equations (read from page image, PDF p. 1):
  - λ_i = (a/P) exp(bP/E) with **a = 0.266 m·Pa, b = 97 V m⁻¹ Pa⁻¹**, attributed to Lloyd 1991 eq. 19. Lloyd's own values in SI are 0.261 m·Pa and 93.8 V m⁻¹ Pa⁻¹, so these differ by 2–4 %.
  - **L_c = 0.25 a_null B_Φ/⟨B_z⟩** (eq. 2), **attributed to Lloyd 1991**. Lloyd's eq. 25 has no 0.25 prefactor (§1.1).
  - Breakdown criterion L_c/λ_i ≫ 1; the maps use L_c/λ_i > 1.
- Findings: near the analytical null the traced L_c is infinite, but 7885 m with the numerical field. Starting 0.5 m below the null gives about 1938 m (read from text, Fig. 4 caption). L_c differs between the ion and electron toroidal directions. **The ionisation cloud forms on the inboard side**, where E is highest and L_c/λ_i is largest; a fast camera confirms this (consistent with Lloyd).
- **Error in the paper** (read from page image, PDF p. 4): it says that at 0.3 V/m instead of 1 V/m, λ_i "will be e³ (=20) times smaller". By eq. (1), λ_i is **larger** at lower E.
- Relevance to GOLEM:
  - GOLEM also has an iron-core transformer and a conducting vessel with τ ≈ 0.11 ms.
  - The paper shows that a breakdown model should compute L_c and E as maps that include the iron core and eddy currents, not as one 0D number.
  - For a 0D model it gives the convention L_eff = 0.25 × (a B_t/B⊥).

---

## 7. Corrections to burnthrough-startup.md and small-tokamaks.md

| # | Existing claim | What the PDFs say | Action |
|---|---|---|---|
| 1 | small-tokamaks.md cites "Stockel J. et al. 2019, Operational Domain..." and says it is paywalled with the abstract only | First author is **V. Svoboda** (with Zhekova, Dimitrova, Marinova, Podolník, Stöckel). Full text now read (§4) | Fix the citation |
| 2 | burnthrough-startup.md §1.2, DYON L_f = 0.25 a (B_φ/B_z) …, and Maviglia's eq. 2, both attributed to Lloyd 1991 | Lloyd 1991 eq. 25 is L ≈ a_eff B_φ/B⊥ **without 0.25**. The fitted effective L (500 m) was about 1/4 of the traced value (2000 m), which is the likely origin of 0.25 (my interpretation) | State that 0.25 is an empirical "effective-average" factor, not part of Lloyd's definition. Decide whether the model's L_c = 60 m is geometric or effective |
| 3 | burnthrough-startup.md §5 (vaft) and Recommendations 1: Lloyd figure of merit "> 1000 V/m (ohmic) or > 100 V/m (ECH)"; PDF list: Lloyd 1991 is the "origin of … E·B_t/B_p figure of merit" | Eq. 15 (E B_φ/B⊥ > 10³ V/m) is the **JET criterion for reliable Ohmic breakdown (Tanga et al.)**, which Lloyd confirms for DIII-D. **No ECH threshold of 100 V/m is stated**; ECH worked at about 120 V/m (B⊥ > 50 G) | Re-attribute; mark 100 V/m as inferred |
| 4 | burnthrough-startup.md Recommendation 1: GOLEM figure of merit "(2 V/m)(0.4 T)/(1 mT) ≈ 800 V/m"; L_f ≈ 8 m at B⊥ ≈ 1 mT uses B_t = 0.4 T | **B_t at breakdown is about 0.05–0.1 T** (Svoboda 2019: 95 mT at confinement onset; Sarancha Fig. 4: about 0.1 T; Svoboda 2016 in the note: 0.052 T). The stray field is "in the range of 0.2 mT" (Sarancha). With E = 3 V/m, B_t = 0.095 T and B⊥ = 0.2 mT, the figure of merit is 1.4×10³ V/m and a B_t/B⊥ = 40 m | Use B_t(t_bd), not the flat-top B_t, in every L_c and figure-of-merit estimate |
| 5 | burnthrough-startup.md Recommendation 1: I_ref ≈ 0.43 kA per mT, "0.4–2 kA for B⊥ = 1–5 mT" | The formula is confirmed by data: **I_crit ≈ 80–100 A** (Sarancha, B⊥ ≈ 0.2 mT gives 85 A) and **30–40 A** (Svoboda 2019, i.e. B⊥ ≈ 0.07–0.09 mT by the same formula). TM-1-MH used ⟨B_φ⟩ ≳ ⟨B⊥⟩ | **I_ref ≈ 30–100 A, not 0.4–2 kA**. The 1–5 mT range for B⊥ is about 10× too high for GOLEM at breakdown |
| 6 | Both notes, Siusko form: E⊥ ≈ E_tor B_tor/B⊥ and τ_loss ≈ a B⊥/E_tor | Valovič: E_tor B_T/B⊥ is the **upper limit** (eq. 2). The measured E⊥ is **half** of it (E⊥ ≈ −5×10⁶ B⊥ at CASTOR). τ ≈ 2aB⊥/E_tor ≈ 2×10⁻⁵ s at 1 mT, 700× faster than Bohm | Keep, with a factor of 1–2 uncertainty |
| 7 | small-tokamaks.md recommendation: "check that failure probability rises at p > ~12–15 mPa" | Svoboda 2019 clean shots run 18–19.5 ms over 12–33 mPa with no trend. Sarancha hydrogen shots run 12–15 ms up to 35 mPa and about 10 ms at 60 mPa. **Neither paper reports failures**, and neither shows a burn-through limit at 12–15 mPa | Drop this expectation as stated; derive it from the shot database |
| 8 | Model and failure definition: "end < 10 ms" counts as a burn-through failure | **Dirty-vessel hydrogen shots last 9.7–11 ms with T_e ≈ 26–40 eV and I_p 1–3 kA.** They burn through and are then flux-limited by their higher U_loop (7–10 V). Sarancha's hydrogen shots end by MHD at q(a) ≈ 2 with random-looking timing | A < 10 ms label mixes burn-through failure, flux-limited high-Z_eff shots and MHD termination. Classify with I_p,max, T_e and Φ at the end |
| 9 | small-tokamaks.md §1.5: Siusko conditioning "~180 °C for 60 min, then He glow 30 min"; R_vessel "~10 mΩ" or "0.001 Ω, inconsistent" | Svoboda 2019 and Sarancha 2021: baking at up to about 200 °C for 60 min, glow 1 Pa, 20 min, 0.5 A. Sarancha: **R_v ≈ 10 mΩ**. Svoboda: **τ_vessel = 0.11 ms** (so L_v ≈ 1.1 µH, my estimate) | Use R_v ≈ 10 mΩ and τ_v ≈ 0.11 ms. This is not the 15.46 ms shell time constant quoted from Kubincová |
| 10 | small-tokamaks.md §1.5: "optimum pressure 7–11 mPa" (Siusko) or 7–15 mPa (Sari) | Sarancha: hydrogen optimum **10–35 mPa at U_CD 500–600 V** (B_t 0.2–0.3 T). Svoboda: clean duration is flat over 12–33 mPa. The U_BD minimum is at 10–14 mPa | The optimum depends on the session; widen the prior |
| 11 | burnthrough-startup.md §1.2: DYON initial state uses γ ≈ 0.002 (Papoular) | Lloyd eq. 31 gives γ/(1−γ) ≈ 5×10⁻³ T_e^{3/2}, i.e. γ ≈ 0.005 at 1 eV and up to 15 % at 10 eV. TM-1-MH: e-i collisions dominate at **n_e/n_a ≳ 4 %** for 10 eV electrons | The threshold depends on T_e; 0.002 is a low-T_e value |
| 12 | small-tokamaks.md table: "τE < 50 µs" and "Te0 < 100 eV" | Sarancha (Spitzer, Z_eff 2.5, reduced a) gives hydrogen T_e(0) ≈ 80–140 eV at I_p,max with U_CD 500–750 V | The cap of about 150 eV still holds; 100 eV is exceeded at high U_CD |
| 13 | burnthrough-startup.md PDF list item 1 calls Lloyd 1991 the origin of the burn-through equations | Lloyd 1991 has **no burn-through power balance**; it covers avalanche theory and ramp-up Poynting analysis only. The 0D burn-through model is Lloyd, Carolan and Warrick, PPCF 38 (1996) 1627 | Keep that 1996 paper on the "PDFs needed" list |

Confirmed claims (no change needed):
- DYON/vaft Townsend field E = 1.25×10⁴ p/ln(510 pL) (torr) = 93.76 p/ln(3.825 pL) (Pa).
- Siusko's α constants A = 3.75 m⁻¹ Pa⁻¹, B = 99 V m⁻¹ Pa⁻¹ are within 2–6 % of Lloyd's 3.825 and 93.8.
- Edge T_e of about 5–10 eV in hydrogen; plasma radius of about 6–7.5 cm; flux limit 0.12 Vs; electron-gun pre-ionisation.

---

## Implications for the GOLEM model

Values marked "my estimate" are derived here; everything else carries its source.

### A. Breakdown (avalanche) criterion to implement

1. **Time-dependent avalanche with growth rate**
   ν(t) = v_e(E/p)·[α(E/p) − 1/L_eff(t)] − 1/τ_conv − 1/τ_drift,
   integrated against the rising U_loop(t) and B_t(t). Declare breakdown when ∫ν dt ≥ ln(n_bd/n_e0). Do not use a single static E_min.
   - α = A p exp(−Bp/E) with A = 3.825 m⁻¹ Pa⁻¹ and B = 93.8 V m⁻¹ Pa⁻¹ (Lloyd; Siusko's 3.75 and 99 are equivalent).
   - Below p ≈ 15–20 mPa at E ≈ 2–4 V/m, GOLEM is in Lloyd's **runaway regime** (E/p > 2–2.5×10⁴ V m⁻¹ torr⁻¹). There, use v = (eEL/2m)^{1/2} (eq. 40–42) instead of v_De = 43E/p.
   - Parallel loss: L_eff = f·a·B_t(t)/B⊥, with f = 1 (Lloyd's geometric definition) or 0.25 (effective DYON/Maviglia convention). Be explicit about which one is used.
   - Convective E×B loss (Valovič): τ_conv ≈ 2aB⊥/E. Treat its coefficient as uncertain by a factor of 2. It sets a p-dependent effective length L_conv ≈ 2aB⊥v/E (≈ 20 m at 10 mPa and 0.2 mT, ∝ 1/p; my estimate). **This is the most likely missing ingredient for the unreproduced breakdown failures below 9 mPa.**
   - Curvature drift: τ_drift ≈ 0.44 a R B_t/T_e ≈ 75–300 µs at B_t = 0.05–0.1 T (my estimate). Include it; it is not negligible at GOLEM's low B_t at breakdown.
   - ln(n_bd/n_e0) ≈ 15–30 for an electron-gun seed, against Lloyd's 41 for n_e0 = 1 m⁻³. Make it a parameter.
2. **Checks against data:**
   - (a) Breakdown 1.0–2.5 ms after the U_CD trigger, later at lower U_CD (Svoboda Fig. 5; Sarancha τ_BD ≈ 1–2 ms). One case lasts 2.3 ms (#27661).
   - (b) U_bd, taken as the U_loop peak, of 6–13 V. It rises with U_CD and weakly with p. E_bd fit: 3.0 V/m at 10 mPa, 3.55 V/m at 20, 4.3 at 30, 4.9 at 5 mPa, diverging at about 3.7 mPa.
   - (c) U_bd independent of wall conditioning.
   - (d) Paschen minimum at p* ≈ 10–14 mPa. **The model's L_eff must satisfy p* ≈ 0.711/L [Pa·m], i.e. L ≈ 50–70 m.** That agrees with the current L_c ≈ 60 m.
   - (e) Low-pressure cutoff of breakdown at p ≈ 1/(A·L) ≈ 4–5 mPa for L = 50–70 m (Townsend only). Adding Valovič convection and a finite ramp or flux budget should move practical failure up to about 8–9 mPa at low U_CD (my estimate; must be tested).
3. **End-of-avalanche switch** (all three agree):
   - ⟨B_θ⟩ ≥ ⟨B⊥⟩, i.e. **I_crit ≈ 425 A × B⊥[mT]**. Observed 30–40 A (Svoboda) and 80–100 A (Sarancha).
   - The transformer voltage-to-current transition, seen as a sharp U_loop drop, when R_pl falls to about R_vessel ≈ 10 mΩ (Sarancha) or n_e ≈ 5×10¹⁷ m⁻³ (TM-1-MH).
   - n_e ≈ (1–2)×10¹⁷ m⁻³ (TM-1-MH, Valovič I_B ≈ 400 A at 1.3 T).

### B. Priors

| Quantity | Prior | Basis |
|---|---|---|
| B_t at breakdown | 0.05–0.15 T (not 0.3–0.5 T) | Svoboda 2019 (95 mT); Sarancha Fig. 4 (about 0.1 T); Svoboda 2016 (0.052 T) |
| Stray B⊥ at breakdown | log-uniform 0.05–0.5 mT, mode about 0.1–0.2 mT | Sarancha "range of 0.2 mT"; I_crit = 30–100 A implies 0.07–0.24 mT; CASTOR optimum compensation 0.6–0.7 mT at 1.3 T (Valovič) |
| B⊥ physics | B⊥ = ε B_t (TF misalignment) + B_vessel(I_v) + iron-core term. If ε dominates, L∥ = a/ε is independent of B_t; L = 60 m implies ε ≈ 1.4×10⁻³ (my estimate). TM-1-MH took 10⁻⁴ B_T as a minimum | Svoboda 2019; Sarancha; Raicu 1987 |
| L_eff (avalanche) | 40–100 m, centre 60 m | Paschen minimum p* = 10–14 mPa; a B_t/B⊥ = 40–115 m for the priors above (f = 1) |
| Vessel | R_v ≈ 10 mΩ, τ_v ≈ 0.11 ms, I_v ≈ 0.8 kA at breakdown | Sarancha; Svoboda Fig. 4 |
| Avalanche duration | 1–2.5 ms | Svoboda; Sarancha |
| T_e in the ionisation phase | 6–7 eV (spectroscopic, TM-1-MH, 24–33 mPa), about 10–15 eV just after the avalanche (Valovič) | Raicu Table 1; Valovič |
| Ionisation-phase duration | Δt = 3.52/(N S_i) with S_i = 5.6×10⁻¹⁸ T_e³ m³/s (5–10 eV). For GOLEM at 10 mPa: 0.13–0.6 ms for T_e = 10–6 eV (my estimate); TM-1-MH measured about 0.4–0.5 ms | Raicu eqs. 5, 12 |
| H₂ dissociation | complete in about 0.1 ms at T_e ≈ 6 eV; burn-through can use atomic H after that | Raicu Fig. 4 |
| Spitzer T_e or Z_eff in the first ~1 ms | biased by runaways (×3–4 at TM-1-MH); exclude from fits | Raicu Fig. 5 |
| Flux before breakdown | 20–25 % of the 0.12 Vs budget | Sarancha |
| Flux at termination | 0.08–0.10 Vs (Svoboda 2019, U_CD ≤ 600 V); 0.10–0.12 Vs (Sarancha) | |

### C. Burn-through and failure modelling

1. **None of the six papers gives a quantitative burn-through criterion for GOLEM.** Lloyd 1991 has only P_rad ~ n_e n_I L(T_e) and O²⁺→O⁵⁺ burn-through during the current rise. Keep the DYON-type power balance from burnthrough-startup.md. Start it with:
   - atomic H (dissociated within 0.1 ms);
   - T_e ≈ 6–10 eV;
   - n_e ≈ 2–5×10¹⁷ m⁻³ at hand-over;
   - I_p ≈ 0.1–0.4 kA.
2. **Wall state controls the flat-top, not breakdown.**
   - Clean vs dirty: duration 19.5 vs 9.7 ms, T_e 58 vs 26 eV, U_loop 4.3 vs 7.0 V, same U_bd (7.5 vs 7.1 V) and similar P_OH.
   - Model the session-level wall state as a Z_eff or impurity-influx parameter that sets U_loop, and so the flux-limited duration. It should not change breakdown.
3. **Redefine "failure".**
   - The "< 10 ms" label catches dirty-vessel flux-limited shots (9–11 ms) and MHD-terminated shots (q(a) ≈ 2), as well as true burn-through failures.
   - Before fitting the 0–44 % per-session failure rates, split them by: I_p,max < ~1 kA (no burn-through); Φ_end ≥ 0.08 Vs with high U_loop (flux-limited); current spikes or drops near q(a) ≈ 2 (MHD).
   - **A session with a 44 % rate is more likely a dirty-wall session than random burn-through scatter** (inference from Svoboda 2019; to be checked against session conditioning logs).
4. **Breakdown failures at low U_CD and low p** (not yet reproduced):
   - Add Valovič convection, the runaway-regime avalanche speed, and the requirement that breakdown completes before the U_loop peak or a flux budget.
   - Expect failures to appear where E_min(p, L_eff) on the actual U_loop(t) ramp is reached late or not at all: below about 8 mPa for L ≈ 60 m, and earlier for larger B⊥ (my estimate).
   - Svoboda 2019's lowest successful points were about 7–8 mPa at U_CD ≥ 340 V, and about 15–20 mPa at U_CD = 300 V (convex hull of Fig. 5). The (p, U_CD) corner below that hull is the region the model should start to fail in.

---

### Figures and pages checked as images

Lloyd PDF pp. 3, 15, 17–21; Valovič PDF pp. 3–6 (p. 6 zoomed); Raicu PDF pp. 2 (Fig. 1 zoomed), 4–10; Svoboda 2019 PDF pp. 3–8; Sarancha PDF pp. 4–8, 11; Maviglia PDF pp. 1, 4. The page renders were temporary (session scratchpad); regenerate them from `pdfs/` with `pdftoppm -f N -l N -r 150`.
