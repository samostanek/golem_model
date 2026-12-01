# Atomic data for impurity radiation and hydrogen ionization (1-300 eV) for the GOLEM model

Research note, round 4c, 2026-12-01. Scope: radiative power coefficients for C, N, O (Fe briefly), non-coronal
effects, hydrogen ionization and radiation, Python tools and data access, and a recommended impurity model for
`gm/plasma.py` and `gm/plasma1d.py`.

**How the numbers were made.** Most numbers below were computed for this note from OpenADAS ADF11 files
(downloaded from `https://open.adas.ac.uk/download/adf11/<class><yy>/<class><yy>_<el>.dat`): `plt96_c/n/o`,
`prb96_*`, `acd96_*`, `scd96_*`, `ccd96_c`, `plt12_h`, `prb12_h`, `acd12_h`, `scd12_h`, `*89_fe`. The parser was
written for this note (log-log bilinear interpolation on the ADF11 grid). ADF11 units are cm^3 s^-1 and W cm^3; all
values here are converted to SI (x 1e-6). Two independent checks:
(1) the Mavrin 2017 polynomial fits in the coronal limit reproduce the ADAS coronal numbers to within ~5 %
(C at 7 eV: 5.26e-32 vs 5.27e-32 W m^3; O at 15 eV: 4.88e-32 vs 4.77e-32);
(2) the hydrogen PRB at 200 eV (3.3e-37 W m^3) matches the NRL bremsstrahlung formula 1.69e-38 sqrt(Te[eV]) W m^3
(2.4e-37) plus a small recombination part. This confirms that ADAS PRB includes bremsstrahlung. Aurora's code also
labels PRB "recombination and bremsstrahlung" (`aurora/radiation.py`, `get_cooling_factors`).

---

## 1. Coronal radiative power coefficients Lz(Te)

Definition: P_rad = n_e n_Z Lz. Coronal: charge-state fractions from n_z S_z = n_{z+1} alpha_{z+1}, with no transport.
Lz = sum_z f_z (PLT_z + PRB_z).

**Table 1. Coronal Lz [W m^3], ADAS (PLT+PRB, '96 files), n_e = 1e18 m^-3** (density dependence over 1e17-1e19 is
≤ 15 % for C; up to ~40 % for N and O on the high-Te side of their peaks). The <Z> column is for carbon.

| Te [eV] | C | <Z>_C | N | O | Fe ('89 data) |
|---|---|---|---|---|---|
| 1 | 3.7e-35 | 0.5 | 5.8e-36 | 7.8e-37 | - |
| 2 | 1.6e-33 | 1.1 | 3.5e-34 | 6.3e-35 | 2.3e-33 |
| 3 | 7.2e-33 | 1.8 | 2.3e-33 | 6.7e-34 | 6.2e-33 |
| 5 | 2.9e-32 | 2.1 | 1.3e-32 | 6.4e-33 | 1.5e-32 |
| 7 | **5.3e-32** | 2.8 | 2.6e-32 | 1.6e-32 | - |
| 10 | 2.6e-32 | 3.7 | **4.6e-32** | 2.9e-32 | 4.7e-32 |
| 15 | 3.2e-33 | 4.0 | 3.3e-32 | **4.8e-32** | 5.3e-32 |
| 20 | 8.8e-34 | 4.0 | 9.3e-33 | 4.5e-32 | 3.7e-32 |
| 30 | 2.3e-34 | 4.0 | 1.6e-33 | 8.4e-33 | 1.7e-32 |
| 50 | 2.2e-34 | 4.1 | 3.4e-34 | 9.7e-34 | 9.2e-32 |
| 70 | 5.0e-34 | 4.5 | 3.3e-34 | 4.2e-34 | **1.7e-31** |
| 100 | 7.3e-34 | 5.2 | 7.3e-34 | 4.4e-34 | 1.3e-31 |
| 200 | 3.0e-34 | 5.9 | 8.7e-34 | 1.4e-33 | 3.3e-32 |
| 300 | 1.7e-34 | 6.0 | 4.6e-34 | 1.0e-33 | 2.4e-32 |

Peaks: C 5.3e-32 W m^3 at ~7 eV (C2+/C3+), with a second hump of 7e-34 at ~100 eV (C4+ to C5+). N 4.6e-32 at
~10 eV. O 4.8e-32 at ~15-20 eV. Each peak is narrow, a factor 2-3 in Te at half maximum. Above the peak Lz falls
by 2 orders of magnitude, because Li-like C3+ burns through to He-like C4+ by ~15 eV. PRB is < 1 % of PLT near the
peaks and 4-10 % in the coronal trough at 30-50 eV. Fe ('89 Abels-van Maanen data; aurora's default PLT for Fe is a different file,
`plt41_fe`) peaks at ~1.7e-31 at ~70 eV and stays > 1.5e-32 over 10-300 eV.

Other sources:
- **Post et al. 1977** (ADNDT 20, 397, DOI 10.1016/0092-640X(77)90026-2) is an average-ion coronal model meant for
  hot plasmas; it is superseded by ADAS below ~100 eV. Its numbers were not reproduced here.
- **Mavrin 2018** coronal fits (Rad. Eff. Def. Solids 173, 388, DOI 10.1080/10420150.2018.1462361) are valid only for
  0.1-100 keV (per the validity warning in cfspopcon `mavrin_coronal.py`). They do not apply to GOLEM.
- **Mavrin 2017** is the useful one for GOLEM: J. Fusion Energy 36, 161-172, DOI 10.1007/s10894-017-0136-z. It is
  non-coronal, covers He, Li, Be, C, N, O, Ne and Ar from 1 eV, and its limit is listed in Section 2.
- **Pütterich et al. 2019** (NF 59 056013, DOI 10.1088/1741-4326/ab0384) gives ADAS-based cooling factors for
  reactor conditions. At low Te it rests on the same ADAS data, so it adds nothing for GOLEM.
- **Summers et al. 2006** (PPCF 48 263, DOI 10.1088/0741-3335/48/2/007) describes the generalized
  collisional-radiative (GCR) method behind the '96 files ("GCR PROJECT" in the file headers).

**Key point for the model.** The fitted Lz_peak = 1-4e-31 W m^3 at 12 eV is 2-8 times the coronal C/N/O peak
(~5e-32). It also sits at a temperature where coronal carbon is already falling. This mismatch is the non-coronal
signature (Section 2).

---

## 2. Non-coronal effects (finite residence time, charge exchange)

### 2.1 Residence-time model (Carolan & Piotrowicz 1983; Mavrin 2017; radas)

Neutral impurity atoms enter at a rate that balances losses. Every charge state leaves the plasma with time constant
tau:

    dn_z/dt = n_e (S_{z-1} n_{z-1} - (S_z + alpha_z) n_z + alpha_{z+1} n_{z+1}) - n_z/tau + Gamma delta_{z,0}

At steady state the fractions depend only on Te, n_e and n_e tau. This is exactly what `radas/steady_state.py`
solves ("refuelled system", loss = 1/ne_tau, ne_tau = inf gives coronal). It is the model of Carolan & Piotrowicz,
Plasma Phys. 25 (1983) 1065, DOI 10.1088/0032-1028/25/10/001 (paywalled, not read). Post (1995) shows the same
physics with a time-integrated variant. For impurities starting neutral, the enhancement is "appreciable" for
n_e tau ≤ 1e10 s cm^-3 = 1e16 m^-3 s (from text, verify). See Post, J. Nucl. Mater. 220-222 (1995) 143,
arXiv plasm-ph/9506003.

**Table 2. Steady-state residence-time Lz [W m^3] (and <Z>), ADAS '96, n_e = 1e18 m^-3, computed for this note.**

| Te [eV] | C coronal | C 1e17 | C 1e16 | C 1e15 | C 1e14 | O coronal | O 1e16 | O 1e15 | O 1e14 |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 7.2e-33 (1.8) | 7.1e-33 | 7.0e-33 (1.0) | 7.7e-33 (0.6) | 8.5e-33 (0.1) | 6.7e-34 | 7.8e-34 | 1.2e-33 | 1.3e-33 |
| 5 | 2.8e-32 (2.1) | 2.7e-32 | 2.6e-32 (1.7) | 2.6e-32 (1.0) | 2.7e-32 (0.4) | 6.4e-33 | 4.6e-33 | 5.3e-33 | 6.8e-33 |
| 10 | 2.7e-32 (3.6) | 6.1e-32 | 7.1e-32 (2.4) | 7.2e-32 (1.7) | 7.5e-32 (0.8) | 2.9e-32 | 2.9e-32 | 2.7e-32 | 2.9e-32 |
| 15 | 3.5e-33 (4.0) | 2.6e-32 | 7.6e-32 (3.0) | 9.9e-32 (2.1) | 1.1e-31 (1.1) | 4.8e-32 | 4.8e-32 | 4.7e-32 | 4.8e-32 |
| 20 | 1.0e-33 (4.0) | 1.2e-32 | 5.8e-32 (3.3) | 1.1e-31 (2.3) | 1.3e-31 (1.2) | 4.6e-32 | 6.3e-32 | 6.2e-32 | 6.1e-32 |
| 30 | 2.8e-34 (4.0) | 4.5e-33 | 3.3e-32 (3.6) | 1.1e-31 (2.7) | 1.5e-31 (1.5) | 9.3e-33 | 7.7e-32 | 8.3e-32 | 7.7e-32 |
| 50 | 2.4e-34 (4.1) | 2.2e-33 | 1.8e-32 (3.8) | 9.0e-32 (3.0) | 1.6e-31 (1.7) | 1.2e-33 | 6.6e-32 | 1.0e-31 | 9.4e-32 |
| 100 | 7.8e-34 (5.2) | 2.8e-33 | 1.2e-32 (3.9) | 6.7e-32 (3.3) | 1.6e-31 (1.9) | 4.9e-34 | 3.6e-32 | 1.1e-31 | 1.1e-31 |
| 200 | 3.6e-34 (5.9) | 3.7e-33 | 1.2e-32 (4.3) | 5.4e-32 (3.4) | 1.4e-31 (2.0) | 1.5e-33 | 2.4e-32 | 9.2e-32 | 1.1e-31 |

The column headers give n_e tau in m^-3 s. Nitrogen behaves in between: at 1e15 it gives 7e-32 to 1.1e-31 over
15-100 eV.

Findings:
- Non-coronal effects do **not raise the peak much**. They raise the peak by ~2-3x, to ~1-1.6e-31 W m^3. What they
  do is **remove the drop above the peak**. At n_e tau = 1e15, C radiates 0.5-1.1e-31 from 15 to 200 eV, which is
  ~400x the coronal value at 30-50 eV.
- <Z> stays well below the coronal value (C ~2-3.5 instead of 4-6). Zeff with fully stripped Z = 6 therefore
  overestimates Zeff and resistivity.
- The fitted Gaussian (Lz_peak ~ 3e-31, centre 12 eV, width 0.9 in ln Te) is 2-3x above the n_e tau = 1e15 carbon
  value and has the wrong shape: it falls above ~30 eV where the non-coronal Lz stays flat.

**Mavrin 2017 polynomial** (coefficients from cfspopcon `mavrin_noncoronal.py` and radas
`mavrin_reference/mavrin_data.yaml`):

    log10 Lz = sum A_k X^i Y^j   (cubic in X, Y; 10 terms; Te piecewise intervals)
    X = log10(Te[eV]),  Y = log10(n_e tau / 1e19 m^-3 s), clipped to Y ≤ 0
    A0 + A1 X + A2 Y + A3 X^2 + A4 X Y + A5 Y^2 + A6 X^3 + A7 X^2 Y + A8 X Y^2 + A9 Y^3

Comparison with Table 2 (C): at n_e tau = 1e16 the fit agrees within ~15 % (10 eV: 8.1e-32 vs 7.1e-32; 50 eV:
1.5e-32 vs 1.8e-32). At 1e15 it is off by up to 1.7x (30 eV: 1.8e-31 vs 1.1e-31). At 1e14 it is erratic: O at
150 eV gives 1.2e-30. radas compares against Mavrin only at n_e tau = 5e15-5e17 (`radas/config.yaml`). The fit
therefore should not be used below ~1e16 m^-3 s, which is GOLEM's start-up range. Mavrin's stated validity range
was not readable (paywalled; see PDFs needed).

Caution: the cfspopcon wrapper declares the Te input in keV, but the bin borders and the polynomial use eV. With
Te in eV the polynomial reproduces ADAS; with keV it does not. Use the coefficients, not the wrapper.

### 2.2 Time-dependent burn-through (impurity released as neutrals at t = 0, fixed Te)

**Table 3. Lz [W m^3] (<Z>) after n_e t, from neutral start, no losses, ADAS '96, n_e = 1e18.**

| Te | C 1e14 | C 1e15 | C 1e16 | C 1e17 | O 1e14 | O 1e15 | O 1e16 |
|---|---|---|---|---|---|---|---|
| 10 | 7.5e-32 (1.0) | 7.0e-32 (1.9) | 7.2e-32 (2.6) | 5.9e-32 (3.2) | 2.8e-32 | 2.7e-32 | 2.9e-32 |
| 20 | 1.3e-31 (1.5) | 1.1e-31 (2.6) | 4.4e-32 (3.6) | 9.0e-34 (4.0) | 6.0e-32 | 6.3e-32 | 6.3e-32 |
| 50 | 1.6e-31 (2.0) | 6.8e-32 (3.4) | 3.5e-34 (4.0) | 2.3e-34 | 9.5e-32 | 1.1e-31 | 5.4e-32 |
| 100 | 1.6e-31 (2.2) | 3.4e-32 (3.7) | 2.1e-33 (4.0) | 1.6e-33 | 1.2e-31 | 1.1e-31 | 1.2e-32 |

Relaxation to coronal needs n_e t ≳ 1e16-1e17 m^-3 s. For GOLEM: n_e ~ 1e17-1e18 during the first 0.1-1 ms gives
n_e t ~ 1e13-1e15. In the flat top, n_e ~ 3e18-1e19 with tau_p ~ 1-5 ms gives n_e tau ~ 3e15-5e16. **GOLEM is
non-coronal throughout**, strongly so at start-up.

### 2.3 Charge exchange with hydrogen neutrals

ADAS `ccd96_c` (thermal CX with H0, T = 10 eV): C3+ 4.7e-15, C4+ 4.1e-15, C5+ 1.6e-14 m^3 s^-1. Compare
radiative+dielectronic recombination ACD at 10 eV of 1.5-3.5e-18 m^3 s^-1. CX recombination exceeds electron
recombination once n0/n_e ≳ 1e-3. Post (1995) gives the same threshold (n0/n_e "of the order of 10-3 or greater",
from text, verify). During burn-through n0/n_e ~ 0.1-10, so CX holds carbon in low charge states and keeps Lz near
1e-31 even at Te ≳ 20 eV. Example from the code in Section 4: coronal C at 30 eV goes from 2.3e-34 to
3.1e-32 W m^3 when n0/n_e = 0.01 is added. In the flat top it matters only if n0/n_e > 1e-3. Add it as
alpha_z -> alpha_z + (n0/n_e) CCD_z. The ADF11 CCD temperature axis is the neutral/ion temperature; taking it equal
to Te, as done here, is an approximation.

### 2.4 Ionization-potential energy sink

PLT excludes the energy spent removing electrons. Out of coronal balance there is a net ionization flux, and the
electron loss per impurity is

    P_e,Z = n_e sum_z [ n_z PLT_z + n_{z+1}(PRB_{z+1} - chi_z alpha_{z+1}) + chi_z S_z n_z ]

Stripping C to C4+ costs 11.26 + 24.38 + 47.89 + 64.49 ≈ 148 eV per atom. The ionization energies are from the
NIST ASD (https://physics.nist.gov/PhysRefData/ASD/ionEnergy.html, queried for this note). C: 11.260, 24.383,
47.888, 64.494, 392.09, 489.99 eV. O: 13.618, 35.121, 54.936, 77.414, 113.90, 138.12, 739.33, 871.41 eV. For
comparison, the radiated energy per ionization event (Lz / Σ f_z S_z, residence-time model, n_e = 1e18) is
270-290 eV (C) and 150-190 eV (O) at 10-20 eV for n_e tau = 1e15. At 1e16 it is 900-1800 eV. The potential sink
(10-65 eV per step for the low stages) is therefore a 5-20 % correction at start-up and negligible later.

---

## 3. Hydrogen

**Table 4. Hydrogen, ADAS '12 (Summers et al.), computed for this note.** S = SCD, R = ACD,
E_ion = 13.6 + PLT/SCD [eV] = electron energy lost per ionization (excitation radiation plus potential).
PRI = PLT + 13.6 eV x SCD is the DYON-style "radiation + ionization" coefficient.

| Te [eV] | S (1e18) [m^3/s] | Voronov S | R (1e18) | PLT (1e18) [W m^3] | E_ion 1e17 | E_ion 1e18 | E_ion 1e19 | PRI (1e18) [W m^3] |
|---|---|---|---|---|---|---|---|---|
| 1 | 2.0e-20 | 7.2e-21 | 5.9e-19 | 2.1e-36 | 941 | 669 | 399 | 2.2e-36 |
| 2 | 1.8e-17 | 9.7e-18 | 2.8e-19 | 3.4e-34 | 164 | 130 | 92 | 3.8e-34 |
| 3 | 1.9e-16 | 1.2e-16 | 1.9e-19 | 1.9e-33 | 91 | 76 | 57 | 2.3e-33 |
| 5 | 1.3e-15 | 9.6e-16 | 1.2e-19 | 7.6e-33 | 56 | 49 | 40 | 1.1e-32 |
| 7 | 3.3e-15 | 2.5e-15 | 8.7e-20 | 1.4e-32 | 45 | 40 | 34 | 2.1e-32 |
| 10 | 6.7e-15 | 5.3e-15 | 6.3e-20 | 2.2e-32 | 38 | 34 | 30 | 3.7e-32 |
| 15 | 1.2e-14 | 9.9e-15 | 4.3e-20 | 3.2e-32 | 33 | 30 | 27 | 5.8e-32 |
| 20 | 1.7e-14 | 1.4e-14 | 3.3e-20 | 3.9e-32 | 30 | 28 | 26 | 7.5e-32 |
| 30 | 2.3e-14 | 2.0e-14 | 2.2e-20 | 4.7e-32 | 28 | 26 | 24 | 9.6e-32 |
| 50 | 2.9e-14 | 2.7e-14 | 1.3e-20 | 5.5e-32 | 26 | 25 | 23 | 1.2e-31 |
| 100 | 3.4e-14 | 3.2e-14 | 6.2e-21 | 6.0e-32 | 26 | 25 | 23 | 1.3e-31 |

- **Voronov fit** for H (ADNDT 65 (1997) 1): S = A (1 + P U^0.5)/(X + U) U^K exp(-U), U = 13.6/Te, with
  A = 2.91e-8 cm^3/s, P = 0, X = 0.232, K = 0.39. These values were verified in Verner's `cfit.f`
  (https://www.pa.uky.edu/~verner/dima/col/cfit.f) and match `gm/plasma.py`. Voronov is the ground-state
  (zero-density) rate. ADAS SCD is the effective GCR rate, which includes step-wise ionization via excited states.
  For n_e = 1e18, ADAS is 15-40 % higher at 5-30 eV (40 % at 5 eV, 26 % at 10 eV, 15 % at 30 eV) and 2-3x higher at
  1-2 eV.
- **E_ion = 30 eV constant is right only above ~15 eV.** At 5 eV the true cost is ~50 eV and at 3 eV ~75 eV, which
  is where burn-through is decided. At high density, and above ~30 eV, it falls to 23-26 eV.
- Recombination (ACD) matters only below ~2 eV: S = R at Te ≈ 1.3 eV for n_e = 1e18. Hydrogen PRB (~2-3e-37 W m^3)
  is negligible.
- **DYON** (Kim et al., NF 53 (2013) 083024, open copy https://scientific-publications.ukaea.uk/wp-content/uploads/Published/Miss26.pdf)
  uses P_rad+iz = V_p PRI(Te) n_e n_0D with PRI from ADAS (its Fig. 3b, 0-20 eV; values not read off here). The
  PRI column above is the same quantity computed from the '12 files. DYON assumes "fully dissociated D gas" and
  ignores the dissociation energy of 2.26 eV per D atom, which it tested (from text, verify). The companion paper is
  Kim, Sips, de Vries, PPCF 55 (2013) 124032, DOI 10.1088/0741-3335/55/12/124032, arXiv 1403.0380.
- **Lyman-series opacity.** With n_H2 ~ 3-5e18 m^-3 and a = 0.085 m, Lyman alpha may be partly trapped at start-up.
  Trapping lowers the effective PLT. This was not quantified here and is a known uncertainty.

**Molecular hydrogen.** GOLEM fills with H2 at a few mPa. The main channel is
e + H2 -> e + H + H via b3Σu+ (and a3Σg+, c3Πu cascading to b). Janev, Reiter & Samm, Jül-4105 (2003)
(https://eirene.de/Documentation/report_4105.pdf), Eq. 97 and Table 24, checked on the rendered pages 41 and 139:

    ln K_diss = b1/T'^b2 + b3/T'^b4 + b5/T'^(2 b6),  T' = T[K]/1e3, valid T' = 1-200 (0.09-17 eV)
    v = 0: b1 = -11.565, b2 = -7.6012e-2, b3 = -78.433, b4 = 0.74960, b5 = -2.2126, b6 = 0.22006

This evaluates to 1.4e-16 (2 eV), 2.4e-15 (5 eV), 5.1e-15 (10 eV) and 5.7e-15 m^3/s (15 eV). The units are assumed
to be cm^3/s in the report, converted here, so verify them. Dissociation is as fast as H ionization at 5-10 eV and
faster below 5 eV. The vertical threshold is ΔE(v=0) = 7.93 eV (Table 23), so each dissociation costs the electrons
≥ 8 eV. About 4.5 eV breaks the bond, and the rest (~1.7 eV per H atom at threshold for v = 0) goes to the
Franck-Condon fragments. H2
ionization (threshold 15.42 eV) and dissociative ionization (18.15 eV and 30.6 eV) are also in the report (from text,
verify). Practical effect: each H2 costs about 8-10 eV more electron energy before its two atoms are ionized. Per
atom this adds ~4-5 eV to E_ion, a ~10-15 % correction at 5-10 eV. It is smaller than the E_ion(Te) correction above.

---

## 4. Python packages and data access

| Package | pip name / version | Licence | Status (Dec 2026) | Useful for GOLEM |
|---|---|---|---|---|
| **aurora** (F. Sciortino) | `aurorafusion` 3.0.6 (PyPI 2025-03); repo pushed 2026-06 | MIT | maintained | `get_atom_data`, `get_frac_abundances` (coronal, optional CX through `n0_by_ne`), `get_cooling_factors` (returns W m^3), `get_atomic_relax_time(..., tau_s=...)`. It downloads ADAS files to a cache automatically. The current `get_frac_abundances` has no ne_tau argument |
| **radas** (CFS) | `radas` 2.0.1 (PyPI 2026-11) | MIT | active | CLI downloads OpenADAS and writes NetCDF of coronal and **steady-state n_e tau** Lz and <Z> (default n_e tau = 5e15, 5e16, 5e17 m^-3 s; set in `config.yaml`); `--time-evolution`. Closest ready-made tool |
| **cfspopcon** | `cfspopcon` 9.0.2 | MIT | active | Mavrin 2017/2018 coefficients, radas reader. Mind the keV/eV issue (Section 2.1) |
| **cherab** | `cherab` 1.6.0 | EUPL-1.1 | active | spectroscopy forward modelling; `cherab.openadas` reads ADF11/ADF15. Heavy for a 0D model |
| **ColRadPy** | `colradpy` 1.1 (2019) | GPL | repo active, PyPI stale | CR solver from ADF04, ionization balance with time dependence. For PEC/line ratios, not needed for Lz |
| **atomic** (cfe316) | not on PyPI (the PyPI `atomic` is unrelated) | MIT | last push 2022 | time-dependent and n_e tau ADAS balance; needs Fortran plus OpenADAS readers |
| FIDASIM | not on PyPI | - | - | beam emission; not relevant |

**Data access.** The direct URL pattern works without login, for example
https://open.adas.ac.uk/download/adf11/plt96/plt96_c.dat. Recommended files: H `{acd,scd,plt,prb}12_h`,
`ccd96_h`; C, N, O `{acd,scd,plt,prb,ccd}96_{c,n,o}` (O CCD: `ccd89_o`); Fe `*89_fe` (aurora uses `plt41_fe`);
Cl `*89_cl`; Mo `*89_mo`. Each file is 10-60 kB for light elements and ~330 kB for Fe.
**Terms**: https://open.adas.ac.uk/terms-and-conditions restricts use to personal, non-commercial use and forbids
redistribution and bundling the files with code without written permission. Download them at run time into a
git-ignored cache, as aurora and radas do; do not commit the .dat files. Whether derived tables may be committed
should be checked with ADAS.

**Minimal code (numpy only)** for reading ADF11 and computing the residence-time Lz. It was tested in pure Python for
this note; the scratch version produced Tables 1-3.

```python
import numpy as np, re
def read_adf11(path):
    L = open(path).read().splitlines(); Z, nd, nt = map(int, L[0].split()[:3])
    i = 2; v = []
    while len(v) < nd + nt: v += [float(x) for x in L[i].split()]; i += 1
    lne, lte = np.array(v[:nd]) + 6, np.array(v[nd:])        # log10 m^-3, log10 eV
    data = {}
    while i < len(L):
        m = re.search(r'Z1=\s*(\d+)', L[i]); i += 1
        if m and L[i-1].lstrip().startswith('-'):
            vals = []
            while len(vals) < nd * nt: vals += [float(x) for x in L[i].replace('-', ' -').split()]; i += 1
            data[int(m.group(1))] = np.array(vals).reshape(nt, nd) - 6   # log10 SI; Te outer, ne inner
    return lne, lte, data
def coef(f, z1, ne, Te):                       # bilinear in log-log, clamped to the grid
    lne, lte, d = f; x = np.clip(np.log10(Te), lte[0], lte[-1]); y = np.clip(np.log10(ne), lne[0], lne[-1])
    it = min(np.searchsorted(lte, x) - 1, len(lte) - 2); it = max(it, 0)
    jd = min(max(np.searchsorted(lne, y) - 1, 0), len(lne) - 2)
    a = (x - lte[it]) / (lte[it+1] - lte[it]); b = (y - lne[jd]) / (lne[jd+1] - lne[jd]); t = d[z1]
    return 10**((1-a)*(1-b)*t[it,jd] + a*(1-b)*t[it+1,jd] + (1-a)*b*t[it,jd+1] + a*b*t[it+1,jd+1])
def lz_netau(F, ne, Te, netau=np.inf, n0_over_ne=0.0):
    """F = dict of read_adf11 for 'scd','acd','plt','prb'(,'ccd'). Returns Lz [W m^3], fractions."""
    Z = max(F['scd'][2]); S = [coef(F['scd'], z+1, ne, Te) for z in range(Z)] + [0.0]
    R = [0.0] + [coef(F['acd'], z, ne, Te) + (n0_over_ne * coef(F['ccd'], z, ne, Te) if 'ccd' in F else 0)
                 for z in range(1, Z+1)]
    A = np.zeros((Z+1, Z+1)); k = 1.0 / netau
    for z in range(Z+1):
        A[z, z] = -(S[z] + R[z]) - k
        if z > 0: A[z, z-1] = S[z-1]
        if z < Z: A[z, z+1] = R[z+1]
    if np.isinf(netau): A[0, :] = 1.0; rhs = np.eye(Z+1)[0]   # coronal: replace one row by normalisation
    else: rhs = -np.eye(Z+1)[0]                               # unit neutral source
    f = np.linalg.solve(A, rhs); f /= f.sum()
    P = sum(f[z] * coef(F['plt'], z+1, ne, Te) for z in range(Z)) + sum(f[z] * coef(F['prb'], z, ne, Te) for z in range(1, Z+1))
    return P, f
```

Index conventions (ADF11): SCD/PLT block Z1 = z+1 belongs to the ion of charge z (z = 0..Z-1). ACD/PRB/CCD block
Z1 = z belongs to the recombining ion of charge z (z = 1..Z).

---

## 5. Recommended minimal impurity model for 0D/1D burn-through and flat top

**Option A: time-dependent charge states for C and O. Recommended for 0D; same in each 1D cell.**
For each species Z ∈ {C (6), O (8)}, states z = 0..Z:

    dn_z/dt = n_e [S_{z-1} n_{z-1} - (S_z + R_z) n_z + R_{z+1} n_{z+1}] - n_z/tau_Z + Gamma_Z delta_{z0}
    R_z = ACD_z + (n0/n_e) CCD_z
    Gamma_Z = Y_Z Gamma_i,out + (n_Z,tot,target - n_Z,tot)/tau_fill            (wall source; or keep n_Z,tot = f_Z n_e)
    n_e = n_i + sum_Z sum_z z n_z ;  Zeff = (n_i + sum z^2 n_z)/n_e
    P_rad = n_e sum_z n_z PLT_z + n_e sum_z n_{z+1} PRB_{z+1}
    P_ion,Z = n_e sum_z chi_z (S_z n_z - R_{z+1} n_{z+1})      (electron energy sink, Section 2.4)

The equations are stiff, because n_e S ~ 1e4-1e6 s^-1. Use implicit Euler on the tridiagonal system (as in the
scratch script used for Table 3) inside the existing sub-cycling. There are 7 + 9 = 16 ODEs. Rates come from a
precomputed table on log Te (and three n_e values), read once at start.

**Option B: effective Lz(Te, n_e tau). Cheapest.** Precompute 2-D tables of Lz and <Z>, <Z^2> on
log10 Te ∈ [0, 2.5] × log10(n_e tau) ∈ [13, 19] with the code in Section 4, then interpolate. Set
n_e tau = n_e min(t - t_breakdown, tau_p) to mimic the time-dependent case. Mavrin 2017 may be used only for
n_e tau ≥ 1e16.

Option A captures the start-up history, CX and the ionization sink. Option B misses the history and CX but gives
the right shape. For GOLEM, both C and O are needed. O radiates up to ~20 eV even in coronal balance and is the
main "burn-through barrier" impurity on a stainless wall with water. C dominates the flat-top non-coronal radiation.

---

## Recommendations for the GOLEM model (prioritized)

1. **Replace E_ion = 30 eV with E_ion(Te, n_e)**, using the hydrogen electron loss
   P_H = n_e n0 [PLT_H(Te, n_e) + 13.6 eV x SCD_H(Te, n_e)] (= n_e n0 PRI), and the ionization rate S = SCD_H from
   `scd12_h`/`plt12_h` (Table 4). If tables are not wanted, keep Voronov for S and use
   E_ion ≈ 24.1 + 225/Te^1.34 eV (Te in eV). This was hand-fitted here to the n_e = 1e18 column and is within 3 % for
   3-100 eV and 13 % low at 2 eV. Note that Voronov S is 15-40 % below ADAS SCD at 5-30 eV. This change matters most
   near 3-8 eV, where burn-through fails.
2. **Replace the Gaussian Lz with a non-coronal Lz(Te, n_e tau)** for C and O (Option B) as a first step. Use
   tau = impurity residence time ~ tau_p (1-5 ms), and n_e (t - t_bd) during start-up. Expect C Lz ~ 0.5-1.6e-31
   W m^3 from 10 to 200 eV at n_e tau ≤ 1e15. At 1e16 expect ~7e-32 at 10-20 eV, falling to ~1e-32 above 100 eV. Refit f_C, f_O (or a single f with fixed C:O
   ratio) against the failure statistics. The old Lz_peak x f_imp product should be roughly preserved at 10-20 eV.
3. **Compute Zeff from charge states**: Zeff = (n_i + Σ z^2 n_z)/n_e with <Z> from the table (C <Z> ~ 2-4 in GOLEM,
   not 6). With f_C = 0.03 and z = 4 this gives Zeff = 1.32 instead of 1.76. This changes Spitzer resistance by 25 %,
   so recalibrate `spitzer_coef`/`eta_mult` together.
4. **Add charge exchange** (R_z += (n0/n_e) CCD_z) when n0/n_e > 1e-3, that is in burn-through. With Option B this is
   not possible; it needs Option A.
5. **Move to Option A** (16 ODEs for C and O, implicit) once 1-4 are calibrated. Add the wall source Γ_Z tied to ion
   outflux, as in DYON. Initialise with neutral impurities at breakdown.
6. **H2 dissociation** at start-up: add n_H2 with K_diss (Janev Eq. 97) and ~8-10 eV electron cost per event,
   or add ~4 eV to E_ion while n_H2 > 0. Low priority.
7. Bremsstrahlung (1.69e-38 Zeff n_e^2 sqrt(Te[eV]) W m^-3, NRL Plasma Formulary) is ~10 W m^-3 at 5e18 m^-3 and
   100 eV. Ohmic heating is ~1e5-1e6 W m^-3 (rough estimate from Ip ~ kA and U_loop ~ 10 V over 0.057 m^3).
   Include it for completeness only. Fe/Cr/Ni (Lz up to 1.7e-31 at 70 eV) would matter only for metal fractions
   ≳ 1e-3. Mo and Cl were not evaluated.
8. Data hygiene: fetch ADAS files into a git-ignored cache, as aurora and radas do, and record the file names and
   years in `params.py`.

## Sources (beyond those cited inline)
- OpenADAS ADF11 files and terms: https://open.adas.ac.uk/adf11, https://open.adas.ac.uk/terms-and-conditions
- aurora: https://github.com/fsciortino/Aurora (`aurora/atomic.py`, `radiation.py`, `adas_files.py`)
- radas: https://github.com/cfs-energy/radas (`steady_state.py`, `config.yaml`, `mavrin_reference/mavrin_data.yaml`)
- cfspopcon: https://github.com/cfs-energy/cfspopcon (`formulas/radiated_power/impurity_radiated_power/mavrin_noncoronal.py`)
- cherab: https://github.com/cherab/core; ColRadPy: https://github.com/johnson-c/ColRadPy; atomic: https://github.com/cfe316/atomic
- Voronov 1997, ADNDT 65, 1, https://www.osti.gov/biblio/589078; code: https://www.pa.uky.edu/~verner/dima/col/cfit.f
- Kim, Sips, de Vries 2013, PPCF 55 124032, arXiv 1403.0380 (DYON overview); Kim et al. 2013, NF 53 083024,
  DOI 10.1088/0029-5515/53/8/083024
- Post 1995, J. Nucl. Mater. 220-222, 143, DOI 10.1016/0022-3115(94)00453-6, arXiv plasm-ph/9506003
- NRL Plasma Formulary (bremsstrahlung): https://www.nrl.navy.mil/News-Media/Publications/NRL-Plasma-Formulary/

## PDFs needed
1. A. A. Mavrin, "Radiative Cooling Rates for Low-Z Impurities in Non-coronal Equilibrium State", J. Fusion
   Energy 36, 161-172 (2017), DOI 10.1007/s10894-017-0136-z. Needed for the stated validity range of n_e tau and Te,
   and the definition of tau (residence vs time-integrated), before using the fits.
2. M. G. Carolan, V. A. Piotrowicz, "The behaviour of impurities out of coronal equilibrium", Plasma Phys. 25,
   1065-1086 (1983), DOI 10.1088/0032-1028/25/10/001. The original n_e tau model; low-Te C/O curves to compare with
   Table 2.
3. H. P. Summers et al., "Ionization state, excited populations and emission of impurities in dynamic finite density
   plasmas: I", PPCF 48, 263 (2006), DOI 10.1088/0741-3335/48/2/007. The GCR basis of the '96 files and the
   time-dependent treatment.
4. H.-T. Kim, W. Fundamenski, A. C. C. Sips, "Enhancement of plasma burn-through simulation and validation in JET",
   NF 52, 103016 (2012), DOI 10.1088/0029-5515/52/10/103016. DYON impurity equations, sputtering yields, neutral
   screening.
5. (Optional) D. E. Post et al., ADNDT 20, 397 (1977), DOI 10.1016/0092-640X(77)90026-2. Historical coronal curves.
6. (Optional) T. Pütterich et al., NF 59, 056013 (2019), DOI 10.1088/1741-4326/ab0384. Open-access copy at
   pure.mpg.de returned 403 to automated fetch.
