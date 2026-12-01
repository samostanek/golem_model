# Verified equations: plasma-circuit coupling and non-coronal impurity radiation

Research note, 2026-12-01. Sources, all read from the local PDFs in `docs/research/pdfs/`:

- **Romero 2010**: J.A. Romero and JET-EFDA Contributors, "Plasma internal inductance dynamics in a tokamak",
  Nucl. Fusion 50 (2010) 115002, doi:10.1088/0029-5515/50/11/115002.
- **Carolan 1983**: P.G. Carolan and V.A. Piotrowicz, "The behaviour of impurities out of coronal equilibrium",
  Plasma Physics 25 (1983) 1065-1086, doi:10.1088/0032-1028/25/10/001.
- **Felici 2012**: F. Felici and O. Sauter, "Non-linear model-based optimization of actuator trajectories for
  tokamak plasma profiles", Plasma Phys. Control. Fusion 54 (2012) 025002, doi:10.1088/0741-3335/54/2/025002.

**Method and labels.**

- Every equation and number from a paper was read from a rendered page image (pdftoppm, 130 dpi, with 200-300 dpi
  zooms). It is marked "(read from page image, PDF p. N, eq. M)".
- "PDF p." is the page index in the local file. All three PDFs start with a one-page IOP cover sheet, so PDF p. N is
  printed page N-1 for Romero and Felici, and printed page 1063+N for Carolan.
- **[fig-read]** marks values read off a figure. The method: render the page at 300 dpi, calibrate the frame from
  the axis frame and the decade tick marks, extract the curve crossings at each T_e column by pixel scan, and
  identify each curve (dashed or solid, which label) in zoomed crops. Reading error is about ±20 % (±0.08 decade). It
  is larger where curves merge, and those cells are flagged.
- **[derived]** marks my own algebra from the cited equations. **[my calc]** marks numbers I computed.
- Sign conventions differ between the papers and are stated in each section.

---

## 1. Romero 2010: energy-consistent plasma inductance and resistance

### 1.1 Geometry and sign convention

- Cylindrical (r, φ, z), axisymmetric. Only the poloidal field (B_r, B_z) is considered. G is the plasma volume, Ω
  its cross-section and Γ its boundary (read from page image, PDF p. 3, text before eq. 1).
- Poloidal magnetic energy (read from page image, PDF p. 3, eq. 1):
  `W = (1/2μ0) ∫_G (B_r² + B_z²) dv`.
  The paper notes that this energy includes the field from external conductors inside G, not only the field of
  the plasma current.
- Vector potential (PDF p. 3, eq. 3): `A = (0, ψ/2πr, 0)`, where ψ is the flux through a circle of radius r about
  the symmetry axis. Then `B_r = −(1/2πr) ∂ψ/∂z` and `B_z = (1/2πr) ∂ψ/∂r` (PDF p. 3, eq. 5).
- Loop voltage at any point (PDF p. 4, eq. 11): `V = −dψ/dt`. At the boundary (PDF p. 4, eq. 12):
  `V_B = −dψ_B/dt`.
- Romero's sign convention: a boundary flux that rises in time gives a negative loop voltage and a negative plasma
  current (read from page image, PDF p. 4, text after eq. 27). Every equation below keeps its sign under
  I → −I, V → −V, so it applies unchanged with GOLEM's positive I_p and U_loop.

### 1.2 Energy and Poynting's theorem

All equations in this subsection are read from the page image, PDF p. 4 (eqs. 9-15), and PDF p. 9-10 (appendix
eqs. 84-106).

- (9) `W = (∫_Ω ψ j dS − ψ_B I)/2`, with dS = dr dz, j the toroidal current density, and `I = ∫_Ω j dS` (10).
- (13) **Poynting's theorem**: `dW/dt + ∫_Ω j V dS = V_B I`.
- (15) `∫_Ω ψ ∂j/∂t dS = ψ_B dI/dt + dW/dt`.
- In the appendix, (96) gives `∫_G (∂A/∂t)·j dv = ∫_G E·j dv = −∫_Ω jV dS`, so ∫ jV dS is the ohmic power input
  (with the paper's signs). (106) restates (13).

### 1.3 Resistance, non-inductive current and the circuit equation

All read from the page image, PDF p. 4, eqs. 16-27.

| Eq. | Equation | Meaning |
|---|---|---|
| (16) | `E = η (j − ĵ)` | Ohm's law; ĵ is the non-inductive current density |
| (17) | `R = ∫_Ω η j² dS / I²` | plasma resistance |
| (18) | `Î/I = ∫_Ω j η ĵ dS / ∫_Ω η j² dS` | non-inductive fraction |
| (19) | `V̂ = R Î = ∫_Ω j η ĵ dS / I` | equivalent non-inductive source |
| (20) | `dW/dt + V_R I = V_B I` | circuit equation (from 13) |
| (21) | `V_R = R (I − Î) = R I − V̂` | resistive voltage |
| (22) | `L_i = 2W / I²` | internal inductance (energy definition) |
| (23) | `V_B = V_R + (1/I) d(½ L_i I²)/dt` | **key relation** |
| (24) | `V_ind = V_B − V_R = (1/I) d(½ L_i I²)/dt` | inductive voltage |
| (25) | `ψ_B = ψ_R + ψ_ind` | flux split |
| (26) | `ψ_R = −∫_0^t V_R dt = −∫_0^t R (I − Î) dt` | resistive flux |
| (27) | `ψ_ind = −∫_0^t V_ind dt = −L_i I + ½ ∫_0^t I (dL_i/dt) dt` | inductive flux |

- Romero says the fluxes in (25) are identified from (23) as in Ejima et al. 1982 (his ref. [3]). Only the sign
  convention differs (PDF p. 4, text after eq. 27). The resistive voltage is therefore the energy-based one:
  V_R I equals the ohmic power.
- **Dimensional note [derived].** (17) integrates over the poloidal cross-section, with dS = dr dz. (13) and (20)
  then require ∫ jV dS = R I², which works only if the "η" in (17)-(19) means 2πr·η_true. Read (17) as
  `R = ∫_G η_true j² dv / I² = P_ohm / I²`. This is the same as GOLEM's R_p = P_ohm/I_p².
- **Expanding (23) [derived, Î = 0]:**
  `V_B = R I + L_i dI/dt + ½ I dL_i/dt`.
  Only **half** of I dL_i/dt appears. A V_B written as R I + d(L_i I)/dt would carry I dL_i/dt in full.

### 1.4 Boundary flux, external inductance, transformer equation

All read from the page image, PDF p. 4-5 (eqs. 28-33) and PDF p. 7 (eqs. 72-73, 79).

- (28) `ψ_B = L_e I + Σ_j M_j I_j`, where L_e is the plasma external inductance and M_j are the mutual inductances
  between the coils and the plasma.
- (29) `M_j = ∫_Ω A_j dl / (I_j N)` and (30) `L_e = ∫_Ω A dl / (I N)`. Both are line integrals of the vector
  potential along a field line covering the boundary. N is the number of turns of that field line.
- (31) Transformer equation: `(L_e + L_i) I + Σ M_j I_j = ψ_R + ½ ∫_0^t I (dL_i/dt) dt`.
- (32) `L_p = L_e + L_i`.
- (33) Valid only when the plasma inductance is held constant: `−Σ M_j dI_j/dt = R (I − Î) + L_p dI/dt`.
- (72) For constant M_j and L_e: `V_B = −L_e dI/dt − Σ M_j dI_j/dt`.
- (79) When L_e and M_j vary in time, the input gains `−Σ I_j dM_j/dt − I dL_e/dt`.

**Plasma-branch equation [derived from 23 + 72, Î = 0, constant L_e and M_j]:**

`V_drive ≡ −Σ M_j dI_j/dt = R I + (L_e + L_i) dI/dt + ½ I dL_i/dt`,  with `R = P_ohm/I²` and `L_i = 2W/I²`.

### 1.5 State-space model and the li normalization

All read from the page image, PDF p. 5 (eqs. 34-45), PDF p. 6 (eqs. 46-70) and PDF p. 7 (eq. 71).

- (34) Current-weighted flux `ψ_C = ∫_Ω ψ j dS / I`. (35) `W = (ψ_C − ψ_B) I / 2`. (36) `L_i I = ψ_C − ψ_B`.
  (38) `V_C = −dψ_C/dt`.
- (39) `I dL_i/dt = 2 (V_R − V_C)` and (40) `L_i dI/dt = V_B + V_C − 2V_R`. These are exact. L_i is steady when
  V_C = V_R, which corresponds to a flat loop-voltage profile.
- (41) First-order closure: `d(V_C − V_B)/dt ≅ −(V_C − V_B)/τ + (k/τ)(V_R − V_B)`. The JET fit is k ≈ 0.98 and
  τ ≈ 1.25 (PDF p. 7, text; the units of τ are not stated there).
- (70) Ejima coefficient `C_E = ψ_R / (μ0 r0 I)`.
- (71) **Normalized li**: `l_i = 4W/(μ0 r0 I²) = 2L_i/(μ0 r0)`, where r0 is the **magnetic-axis** radius. The paper
  calls this normalization the ITER standard.
- Romero defines **no li(1) or li(3)**. His only normalization is (71), with r0 in place of R0.
- Section 7 (PDF p. 7-8, eqs. 80-83) states that current ramp rates and li changes are correlated through a common
  cause, the applied inductive voltage (24). Ramp rates do not cause the li changes.

### 1.6 What a loop measures: at the boundary vs outside

- **At the plasma boundary**, the loop voltage is V_B = −dψ_B/dt (eq. 12). Using (23):
  `V_B = R I + L_i dI/dt + ½ I dL_i/dt` (GOLEM sign).
  In a 1D model this is the edge loop voltage `U_a = 2πR0 η(a) j(a)` [derived]. The Poynting theorem (13) then
  holds automatically.
- **A pickup loop outside the plasma** [derived from (28)-(30) applied to the loop instead of the plasma boundary].
  Its flux is `ψ_loop = M_lp I + Σ_j M_lj I_j`, so (GOLEM sign):
  `U_loop = V_drive − M_lp dI/dt − (passive-structure terms) = U_a + (L_e − M_lp) dI/dt`.
  - For a concentric toroidal loop at minor radius b, large aspect ratio: `M_lp ≈ μ0R0(ln(8R0/b) − 2)` and
    `L_e − M_lp ≈ μ0R0 ln(b/a)`.
  - Both loops encircle the transformer core, so the primary EMF cancels in the difference.
  - Chamber eddy currents add their own −M_l,ch dI_ch/dt and +M_p,ch dI_ch/dt terms.

### 1.7 Which GOLEM formula is wrong, and by how much

GOLEM now uses `V = R_p I_p + d(L_p I_p)/dt`, with `R_p = P_ohm/I_p²` and
`L_p = μ0R0(ln(8R0/a) − 2 + li/2)`, that is L_e = μ0R0(ln(8R0/a) − 2) and L_i = μ0R0 li/2.

- **Wrong term.** `d(L_p I_p)/dt = (L_e + L_i) dI_p/dt + I_p dL_i/dt`. With the energy-based R_p, Romero (23)
  requires only `½ I_p dL_i/dt`. GOLEM's V is too large by
  `ΔV = ½ I_p dL_i/dt = (μ0R0/4) I_p dli/dt = 1.257×10⁻⁷ H · I_p · dli/dt` [derived; my calc for R0 = 0.40 m].
- **Energy error.** The circuit delivers ΔV·I_p = ½ I_p² dL_i/dt more power than the plasma absorbs. The plasma
  absorbs `P_ohm + d(½ L_i I_p²)/dt`.
- **Size [my calc, assumed dli/dt; compute it from your own li(t)].**

  | I_p | dli/dt | ΔV |
  |---|---|---|
  | 1 kA | 1000 s⁻¹ | 0.13 V |
  | 3 kA | 300 s⁻¹ | 0.11 V |
  | 5 kA | 100 s⁻¹ | 0.06 V |

  - That is roughly 1-3 % of a 5-10 V loop voltage, but up to ~10 % of the inductive term L_p dI_p/dt.
  - As a resistance error: `ΔR/R_p = (μ0R0/4)(dli/dt)/R_p`. For R_p ≈ 1-3 mΩ and dli/dt = 300-1000 s⁻¹ it is
    about 1-13 %. This error goes straight into the fitted Z_eff: when li rises during current penetration, the
    fitted R_p, and so Z_eff, comes out too low.
  - It is largest during the current rise, when li changes fastest.
- **Second, larger risk: what U_loop is compared with.**
  - Comparing the measured pickup-loop U_loop with the full V_drive = U_a + L_e dI_p/dt overestimates it by
    M_lp dI_p/dt (§1.6). With L_e = 0.82 μH [my calc] and a loop at b ≈ 0.10 m, M_lp ≈ 0.74 μH. At
    dI_p/dt = 1 MA/s that is about 0.7 V.
  - Comparing with U_a alone underestimates it by μ0R0 ln(b/a) dI_p/dt ≈ 0.08 μH × dI_p/dt.
  - The real loop position and the chamber current decide the correct term.

---

## 2. Felici & Sauter 2012 (Predictive-RAPTOR)

### 2.1 Coordinates and the flux diffusion equation

- ρ = ρ_tor = √(Φ/πB0), where Φ is the toroidal flux. ρ_e is the edge value and ρ_N = ρ/ρ_e. The flux-surface
  geometry is fixed in time (read from page image, PDF p. 5, section 2).
- (1) `j_∥ = σ_∥ E_∥ + j_bs + j_cd` (PDF p. 5).
- (2) Flux diffusion, assuming Ḃ0 = 0 (PDF p. 5):
  `σ_∥ ∂ψ/∂t = (R0 J²/(μ0 ρ)) ∂/∂ρ( (G2/J) ∂ψ/∂ρ ) − (V'/(2πρ)) (j_bs + j_ext)`.
- (3) `J = R B_φ/(R0 B0)`, `V' = ∂V/∂ρ` and `G2 = (V'/4π²) ⟨(∇ρ)²/R²⟩` (PDF p. 5). Flux-surface averages are
  defined as ⟨Q⟩ = ∂/∂V ∫ Q dV, and j_∥ = ⟨j·B⟩/B0.
- **Conductivity.** `σ_∥(ρ,t) = c_neo(ρ) σ_Spitzer(T_e(ρ,t))`, following Sauter (their ref. [22], eq. 13).
  - c_neo is computed once for a given equilibrium and T_e profile, then held fixed (PDF p. 5-6, bullet).
  - The PDF prints "σ_Spitzer ∼ T_e^(−3/2)". This is a misprint: Spitzer conductivity scales as T_e^(+3/2).
- Bootstrap current (4) and the ECCD source (5), with c_cd = 1×10¹⁵ A W⁻¹ m⁻⁵ eV⁻¹ (PDF p. 6), are not needed for
  ohmic GOLEM.

### 2.2 Boundary conditions

All read from the page image, PDF p. 6.

- (6) Axis: `∂ψ/∂ρ |_{ρ=0} = 0`.
- (7) **Robin condition: transformer flux as input.**
  `L_ext [ (G2/μ0) ∂ψ/∂ρ ]_{ρ=ρe} + ψ(1,t) = Ψ_OH(t) = ∫_{t0}^t V_OH dt`.
  The paper describes L_ext as "the mutual inductance between the Ohmic coil transformer and the plasma boundary".
- (8) **Neumann condition: prescribed current.** `[ (G2/μ0) ∂ψ/∂ρ ]_{ρ=ρe} = I_p(t)`.
- There is no option that prescribes V_loop directly as a Dirichlet condition. The choice is I_p(t) or Ψ_OH(t)
  (PDF p. 8, eq. 37).
- **Same as Romero and ASTRA option 3 [derived].** Felici's sign is U_pl = +∂ψ/∂t (eq. 16) and I_pl comes from
  eq. (9). Differentiating (7) gives
  `L_ext dI_p/dt + U_pl(ρ_e) = V_OH`.
  This is Romero (72) with L_ext ≡ L_e and V_OH ≡ −Σ M_j dI_j/dt. It is also the ASTRA circuit condition quoted in
  `transport-codes-numerics.md` §1.3.
- In the finite-element form, (7) enters as a boundary term on the last basis function (PDF p. 24, eqs. A.2, A.5,
  A.9, A.10):
  - `d_BC = μ0/L_ext` added to `[D_ψ]_{nsp,nsp}`;
  - `b_BC = μ0/L_ext` multiplying the input Ψ_OH;
  - for (8), `d_BC = 0` and `b_BC = μ0` multiplying I_p.

### 2.3 Derived quantities

All read from the page image, PDF p. 6, eqs. 9-17.

- (9) `I_pl(ρ) = (G2/μ0) ∂ψ/∂ρ`.
- (10) `j_tor = (2πR0/(μ0 V')) ∂/∂ρ (G2 ∂ψ/∂ρ)`.
- (11) `j_∥ = (2πR0 J²/(μ0 V')) ∂/∂ρ ((G2/J) ∂ψ/∂ρ)`.
- (12) `ι = 1/q = ∂ψ/∂Φ = (1/(2πB0ρ)) ∂ψ/∂ρ`.
- (13) Magnetic shear `s = (2V/q) ∂q/∂V = (2V/(ρV')) (1 − ρ (∂²ψ/∂ρ²)(∂ψ/∂ρ)⁻¹)`.
- (14) `W_i = (1/2μ0) ∫_0^ρ (∂ψ/∂ρ)² G2 dρ`.
- (15) `L_i = 2W_i/I_pl²` (H).
- (16) `U_pl = ∂ψ/∂t`.
- (17) `P_OH = U_pl j_tor/(2πR0)` (W m⁻³). This neglects heating from moving flux surfaces.
- Normalized internal inductance (text after eq. 17): `l_i = 2L_i(ρ_e)/(μ0 R0)`. This is normalized by R0, while
  Romero normalizes by r0.

**Cylindrical reduction for GOLEM [derived].** Take ρ = r, J = 1, V' = 4π²R0 r, so G2 = r/R0. Then:

- (2) becomes `∂ψ/∂t = (η/μ0)(1/r) ∂/∂r(r ∂ψ/∂r)`.
- (9) becomes `I(r) = (r/(μ0R0)) ∂ψ/∂r`.
- (14) becomes `W = (μ0R0/2) ∫_0^a I(r)²/r dr`.
- So `L_i = μ0R0 ∫_0^1 (I/I_p)² dx/x = μ0R0 li/2`, with `li = 2∫_0^1 (I/I_p)² dx/x` and x = r/a.

This confirms the ψ and I(r) forms and the li formula in `transport-codes-numerics.md` §2.1 and §2.3.

### 2.4 Electron energy equation (for reference)

All read from the page image, PDF p. 7, eqs. 18-31.

- (18) `V' ∂(n_e T_e)/∂t = ∂/∂ρ (G1 V' n_e χ_e ∂T_e/∂ρ) + V' P_e`, with G1 = ⟨(∇ρ)²⟩ and ∂V'/∂t = 0.
  - P_e = P_OH + P_aux.
  - The paper says equipartition, radiation and recombination sinks were neglected.
- (20)-(21) `χ_e = χ_neo + c_ano ρ q F(s) + χ_central e^(−ρ²/δ0²)`, with
  `F(s) = a_ic/(1 + exp(w_ic(d_ic − s))) + (1 − a_ic)`.
- (22) `∂T_e/∂ρ|_0 = 0` and (23) Dirichlet `T_e|_{ρ=1} = T_e,edge(t)`.
- (24)-(31) Compact form:
  - `m_ψ ∂ψ/∂t = ∂/∂ρ(d_ψ ∂ψ/∂ρ) + f_ψ + Σ S_i,ψ P_i`
  - `m_Te ∂T_e/∂t = ∂/∂ρ(d_Te ∂T_e/∂ρ) + f_Te + Σ S_i,Te P_i`
  - with `m_ψ = σ_∥ μ0 ρ/(J² R0)`, `d_ψ = G2/J`, `m_Te = V' n_e`, `d_Te = G1 V' n_e χ_e` and
    `f_Te = V' P_OH(ψ, ψ̇)`.
- The paper notes that T_e evolves more than ten times faster than the current diffuses, and that the stiffness in
  χ_e(s) motivates a fully implicit scheme (PDF p. 7, text after eq. 23).

### 2.5 Numerical scheme

- **Space** (PDF p. 8, eqs. 32-34).
  - Finite elements. ψ and T_e are expanded in non-periodic **cubic B-splines** Λ_α(ρ) on a non-equidistant knot
    set.
  - The basis is chosen so that every element has zero derivative at ρ = 0. The Neumann axis conditions (6) and
    (22) are therefore satisfied automatically.
  - Projecting and integrating by parts gives (35)-(36):
    `0 = −M_ψ(T̂_e) ψ̂̇ − D_ψ ψ̂ + B_ψ(T̂_e) u + f_ψ(ψ̂, T̂_e)` and
    `0 = −M_Te T̂̇_e − D_Te(ψ̂, T̂_e) T̂_e + B_Te u + f_Te(ψ̂, ψ̂̇)`.
  - (37) Input vector: `u = [P_1 … P_m, Ψ_OH]ᵀ` if (7) is used, or `[P_1 … P_m, I_p]ᵀ` if (8) is used.
  - The matrix elements are in (A.1)-(A.10), PDF p. 24.
- **Time** (PDF p. 9, eqs. 41-44).
  - θ-method: `ẋ = (x_{k+1} − x_k)/Δt` and `x = θ x_{k+1} + (1 − θ) x_k`.
  - **θ = 1, fully implicit**, solved for `f̃(x_{k+1}, x_k, u_k) = 0` by **Newton-Raphson**.
  - The Jacobian is analytic, written out in blocks in (A.21)-(A.26) (PDF p. 25).
  - The Newton step is `J d = f̃` (A.27), `x^{(i+1)} = x^{(i)} + τ d` (A.28), with full steps τ = 1.
  - The stop criterion is `‖f̃‖ < ε_Newton`, with ε of about 10⁻⁹ (A.29).
  - The initial guess is `x_{k+1}^{(0)} = x_k + (x_k − x_{k−1})` (Algorithm 1, PDF p. 25).
- **Forward sensitivities** (PDF p. 9, eq. 45):
  `0 = ∂f̃/∂x_{k+1} · ∂x_{k+1}/∂p + ∂f̃/∂x_k · ∂x_k/∂p + ∂f̃/∂u_k · ∂u_k/∂p + ∂f̃/∂p`.
  - The first Jacobian is already factored in the Newton step.
  - The second has the same structure, with Δt → −Δt and θ → (1−θ).
  - So each parameter costs one extra linear solve per step.
- **Convergence and cost** (PDF p. 26, Fig. A1 and text; PDF p. 4).
  - The spatial error scales as ~1/n_kts³. n_sp ≥ 11 gives under 1 % error.
  - The time error is first order in Δt. Δt = 1 ms gives a few-percent error against a ~5 ms confinement time.
  - The error is linear in ε_Newton. The cost is nearly linear in n_kts and 1/Δt and very weak in ε_Newton.
  - The paper recommends `Δt < τ_E/5` and about 11 radial grid points (PDF p. 4).
  - Reported timing: with Δt = 1 ms, n_kts = 11 and ε = 10⁻⁶, one evolution of 101 steps takes about 1 s, and a
    9-parameter optimization about 3 min (Matlab, Xeon X5560).
- An earlier RAPTOR model (their ref. [12]) used finite differences and a mixed implicit-explicit integrator. This
  paper replaced them with finite elements and a fully implicit scheme (PDF p. 4, section 1.2).

### 2.6 What carries over to a JAX implementation for GOLEM

- **Time stepping.** One residual function f̃(x_{k+1}, x_k, u_k) holds ψ (or I) and T_e, plus I_p and the circuit
  currents when using the Robin/circuit condition. Solve it with θ = 1 and a fixed number of Newton steps, using
  `jax.jacfwd` for the Jacobian.
  - The state vector is small (2 × ~20-40 nodes plus 2-3 circuit currents), so a dense LU per step is cheap.
- **Sensitivities.** Felici's eq. (45) is exactly what implicit differentiation of the converged step gives.
  - Use `jax.lax.custom_root` or a custom JVP that reuses the factored Jacobian.
  - Forward mode (jvp) fits a handful of fit parameters (Z_eff, χ amplitude, edge T_e, impurity fraction).
  - Reverse mode through `lax.scan` with checkpointing fits many parameters.
- **Time step.** Δt < τ_E/5 gives Δt ≲ 20-50 μs for GOLEM's τ_E of about 0.1-0.25 ms. This is a TCV-based guide;
  the cold-start resistive edge may need smaller steps (see `transport-codes-numerics.md` §5).
- **Robin coupling.** Put the circuit equation into the boundary row (d_BC, b_BC above), as Felici does. Do not lag
  it by a step.

---

## 3. Carolan & Piotrowicz 1983: non-coronal radiation

### 3.1 Model

- **Atomic data and processes.**
  - Processes: electron-impact ionization, radiative and dielectronic recombination, and charge exchange (CX) with
    thermal H neutrals. The density dependence of dielectronic recombination is neglected (PDF p. 4).
  - Atomic data come from the TFR MAKOKOT code, except Fe I-VII (Uchikawa et al.) and Mo I-XXIII (Post average-ion
    model) (PDF p. 9).
- **CX rate** (read from page image, PDF p. 5, eq. 1): `α_cx = ε (n0/n_e) σ1v1`.
  - The PDF prints `σ1v1 = 5.5 × 10¹⁴ q^(3/4) m³ s⁻¹`. The exponent must be −14: σ ≈ 2.75×10⁻¹⁹ m² at
    v1 = 2×10⁵ m/s, consistent with Fig. 1 on the same page.
  - ε = ⟨σv⟩/(σ1v1) is a correction factor applied to n0/n_e.
  - Text (PDF p. 4): above n0/n_e ≈ 3×10⁻⁶, CX lowers the charge state enough to enhance radiation noticeably.
- **Rate equations** (PDF p. 6, eq. 2). y_k is the fractional abundance of state k; k = 1 is the neutral and
  charge = k − 1. Transport is neglected:
  `dy_k/dt = n_e (y_{k−1} S_{k−1} − y_k (S_k + α_k) + y_{k+1} α_{k+1})`.
  - The equations are solved analytically by eigen-decomposition after symmetrization `v_k = T_k y_k`, with
    `T_k = (α_2…α_k / S_1…S_{k−1})^(1/2)` (PDF p. 6-8, eqs. 3-11).
  - The zero eigenvalue gives the coronal steady state `y_{k+1}/y_k = S_k/α_{k+1}` (PDF p. 8, eq. 12).
- **Radiated power** (PDF p. 8-9, eqs. 13-18): `P = Σ_k (P_kl + P_kr + P_kd + P_kc + P_kBr)`.
  - Line: `P_kl = n_e n_I y_k Σ_n Q_kn ΔE_kn` (14).
  - Radiative recombination: `n_e n_I y_k α_rr,k (χ_{k−1} + ⟨E_e⟩)` (15).
  - Dielectronic: `n_e n_I y_k α_dr,k (χ_{k−1} + E_k)` (16).
  - CX: `n_e n_I y_k α_cx,k χ_{k−1}` (17).
  - Bremsstrahlung: `P_kBr = 1.53×10⁻³⁸ n_e n_I y_k T_e^(1/2) (k+1)² W m⁻³` (18), SI.
    - (k+1)² is as printed. The charge of state k is k−1 by eq. (19), so (k−1)² is probably meant.
    - T_e is presumably in eV.
- **Charge** (PDF p. 9-10, eqs. 19-22):
  - `⟨Z⟩ = Σ y_k (k−1)`, `⟨Z²⟩ = Σ y_k (k−1)²` and `Δn_e = Σ_I n_I ⟨Z⟩_I`.
  - `Z_eff = (n_i + Σ_I n_I ⟨Z²⟩_I)/n_e`, with n_i the proton density.
  - Approximation: `⟨Z²⟩ ≈ ⟨Z⟩²` for ⟨Z⟩ > 1, and ⟨Z²⟩ ≈ ⟨Z⟩ otherwise.

### 3.2 Definition of τ: two different meanings

1. **n_e τ in Figs. (c) and (d)**: the time integral ∫n_e dt since the impurity entered **as neutrals** a plasma at
   fixed T_e, with no loss (PDF p. 10-11, and PDF p. 22, conclusions). These are "time-dependent" curves: the
   instantaneous P/(n_e n_I) of one batch.
2. **n_e τ_I in Figs. (e) and (f)**: τ_I is the impurity confinement time (time in plasma). The figures show a time
   average over 0…τ_I (read from page image, PDF p. 21-22, eqs. 23-28):
   - `⟨z̄⟩ = (1/n_eτ) ∫_0^{n_eτ} ⟨z⟩ d(n_e t)` (23).
   - `E_I = ∫_0^{n_eτ} (P_I/(n_e n_I)) d(n_e t)` (25).
   - `P_I/(n_e n_I) = Σ_k y_k R_k` (26).
   - `P̄_I = n_I E_I/τ` (28).
   - The figures plot `P̄_I/(n_e n_I) = E_I/(n_e τ)`.
   - With constant densities and every ion staying **exactly** τ_I, this time average equals the ensemble average
     over a steady influx (PDF p. 21). Ion ages are uniformly distributed on [0, τ_I], not exponentially.
- Solid curves in (c) and (d) are the **steady state with neutral H**, at ε n0/n_e = 0, 10⁻⁶, 10⁻⁵, 10⁻⁴. The
  ε n0/n_e = 0 curve is the **coronal** limit. Figures (e) and (f) include no neutrals.
- **Units.** All are SI: P/(n_e n_I) in W m³, n_e τ in m⁻³ s, T_e in eV. Nothing needs converting from cgs.

### 3.3 Time to reach coronal equilibrium, n_e τ_ss

Definition: P and ⟨Z⟩ both within 1 % of their coronal values, starting from neutrals (PDF p. 10). The text gives
peaks of about 2×10¹⁸ for light impurities (PDF p. 11).

| T_e [eV] | 3 | 5 | 7 | 10 | 15 | 20 | 30 | 50 | 70 | 100 | 150 | 200 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C, Fig. 3(a), PDF p. 12 | 6e16 | 2.6e16 | rising edge, ~8e17 | 1.1e18 | 1.7e17 | 6e16 | 2.5e16 | 2.3e18 | 2.3e18 | 2.1e18 | 8e17 | 4.5e17 |
| O, Fig. 4(a), PDF p. 14 | 2.6e16 | 9e16 | 4.4e16 | 3.4e16 | 2.8e16 | rising edge, ~5e17 | 8.8e17 | 1.6e17 | 7.6e16 | rising edge, ~6e17 | 1.6e18 | 2.3e18 |

[fig-read], in m⁻³ s. C has a narrow minimum near 43 eV (about 1.5e16) followed by a jump to about 2e18. The C peak
near 8.5 eV is about 1.8e18.

### 3.4 Carbon radiation P/(n_e n_I) [W m³]

**Fig. 3(f): ensemble (time) averaged over a residence time τ_I** (PDF p. 13) [fig-read]. These are the values to
use for a plasma with a steady impurity influx.

| T_e [eV] | n_eτ_I = 1e14 | 1e15 | 1e16 | 1e17 | 1e18 |
|---|---|---|---|---|---|
| 5 | 2.4e-32 | ~3.2e-32 | ~4e-32 | ~4e-32 | ~4e-32 (three curves merged, 3.1-4.1e-32) |
| 10 | 6.4e-32 | ~9.5e-32 | ~9.5e-32 | ~9.5e-32 (merged, 8-11e-32) | 5.1e-32 |
| 20 | 1.2-1.4e-31 (crosses 1e15) | 1.2-1.4e-31 | 7.5e-32 | 1.2e-32 | 1.8e-33 |
| 50 | 1.4e-31 | 1.0e-31 | 1.5e-32 | 1.9e-33 | 4.6e-34 |
| 100 | 1.2e-31 | 6.3e-32 | 1.1e-32 | 4.1e-33 | 1.9e-33 |
| 200 | 1.0e-31 | 4.7e-32 | 1.6e-32 | 5.8e-33 | 1.1e-33 |

**Fig. 3(d): time-dependent, neutral start, at n_e τ; coronal = solid ε n0/n_e = 0** (PDF p. 13) [fig-read].

| T_e [eV] | 1e14 | 1e15 | 1e16 | 1e17 (label grouped with 1e18) | **coronal** | ε n0/n_e = 1e-4 |
|---|---|---|---|---|---|---|
| 5 | 2.4e-32 | 3.1e-32 | ≈ coronal | ≈ coronal | 3.9e-32 | ≈ coronal |
| 10 | ~1.0e-31 | ~1.0e-31 | ~1.0e-31 | 7.3e-32 | ~3.5e-32 (3.3-4.3) | 8.4e-32 |
| 20 | 1.4e-31 | 1.4e-31 | 3.9e-32 | ~7e-34 (merged with coronal) | 6.5e-34 | 1.3e-32 |
| 50 | 1.7e-31 | 5.3e-32 | ~3.5e-34 (≈ coronal) | ≈ coronal | 3.4e-34 | 2.1e-33 |
| 100 | 1.4e-31 | 2.2e-32 | 4.2e-33 | 2.8e-33 | 1.1e-33 | ~5e-33 |
| 200 | 1.1e-31 | 2.0e-32 | 1.1e-32 | 2.4e-33 | 3.7e-34 | 6.8e-33 |

- Coronal C peaks at about 8×10⁻³² W m³ near 8 eV.
- Other solid curves: ε = 10⁻⁵ gives 2.1e-33 (20 eV), 5.0e-34 (50), 2.1e-33 (100) and 1.4e-33 (200). ε = 10⁻⁶
  gives 8.1e-34 (20), 1.3e-33 (100) and 5.0e-34 (200).

**Fig. 3(e): ensemble-averaged mean charge ⟨Z⟩ of C** (PDF p. 13) [fig-read].

| T_e | 1e14 | 1e15 | 1e16 | 1e17 | 1e18 |
|---|---|---|---|---|---|
| 5 | 0.74 | 1.2 | ~1.5 | ~1.5 | ~1.5 |
| 10 | 0.56 | 1.3 | 2.0 | 2.6 | 3.2 |
| 20 | 0.97 | 2.0 | 3.1 | 3.9 | 3.9 |
| 50 | 1.4 | 2.8 | 3.8 | 4.0 | 4.0 |
| 100 | 1.6 | 3.2 | 3.9 | 4.2 | 4.9 |
| 200 | 1.7 | 3.4 | 4.2 | 5.2 | 5.9 |

### 3.5 Oxygen radiation P/(n_e n_I) [W m³]

The y axes of Figs. 4(d) and 4(f) span 10⁻³⁰ to 10⁻³⁴ (4 decades).

**Fig. 4(f): ensemble averaged** (PDF p. 15) [fig-read]. Above about 50 eV the 1e14 and 1e15 curves were assigned
from the right-edge label order (1e15 on top).

| T_e [eV] | 1e14 | 1e15 | 1e16 | 1e17 | 1e18 |
|---|---|---|---|---|---|
| 5 | 1.0-1.5e-32 (all) | | | | |
| 10 | 3.4-3.9e-32 (all) | | | | |
| 20 | 5.9e-32 | 6.8-7.8e-32 | 6.8-7.8e-32 | 6.8-7.8e-32 | 6.8-7.8e-32 |
| 50 | ~9.8e-32 | ~9.8e-32 | 7.9e-32 | 1.7e-32 | 2.8e-33 |
| 100 | 7.2e-32 | 9.7e-32 | 3.8e-32 | 4.4e-33 | 9.1e-34 |
| 200 | 6.1e-32 | 8.2e-32 | 2.1e-32 | 5.1e-33 | 2.5e-33 |

**Fig. 4(d): time-dependent; coronal = solid ε = 0** (PDF p. 15) [fig-read].

| T_e [eV] | 1e14 | 1e15 | 1e16 | 1e17 | **coronal** |
|---|---|---|---|---|---|
| 5 | 1.1-1.3e-32 | 1.1-1.3e-32 | 1.1-1.3e-32 | ≈ coronal | ~9e-33 |
| 10 | 3.5-3.8e-32 (all merged) | | | | ~3.5e-32 |
| 20 | 6.8-7.7e-32 (all merged) | | | | ~7e-32 |
| 50 | ~1.0e-31 | 8.4e-32 | 5.5e-32 | ~1.5e-33 | 1.1e-33 |
| 100 | 1.0e-31 | ~8.5e-32 | 6.3e-33 | ~5.5e-34 | 5e-34 |
| 200 | 7.8e-32 | 6.9e-32 | 4.0e-33 | 3.1e-33 | 1.9e-33 |

Coronal O peaks at about 7.8×10⁻³² W m³ near 22 eV.

### 3.6 Iron and molybdenum (ensemble averaged, Figs. 5(f), 6(f))

The x axes of these figures span about 4.5 decades (1 eV to beyond 10⁴ eV). They were calibrated on the decade
tick marks, about 232 px per decade at 300 dpi, and not on the frame.

| T_e [eV] | Fe 1e14 | Fe 1e15 | Fe 1e16 | Fe 1e17-1e18 | Fe coronal (5(d), ε=0) | Mo 1e14 | Mo 1e15 | Mo 1e16-1e18 |
|---|---|---|---|---|---|---|---|---|
| 5 | 9.1e-31 | 4.3e-31 | 2.2e-31 | 1.3-1.4e-31 | 1.2e-31 | 6.2-7.3e-31 (all) | | |
| 10 | 7.4e-31 | 4.3e-31 | 2.7e-31 | 2.3e-31 | 2.2e-31 | 1.1-1.2e-30 (all) | | |
| 20 | 6.6e-31 | 4.5e-31 | 2.9e-31 | 2.5e-31 | 2.4e-31 | 1.6e-30 | 1.4e-30 | 1.3e-30 |
| 50 | 5.7e-31 | 4.4e-31 | 3.5e-31 | 3.1e-31 | 3.0e-31 | 1.7e-30 | 1.4e-30 | 1.0-1.1e-30 |
| 100 | 3.4-4.6e-31 (all merged) | | | | 3.4e-31 | 1.6e-30 | 1.2e-30 | 7.4e-31 / 4.6e-31 / 3.6e-31 |
| 200 | 3.4-4.1e-31 (top three) | | | 2.0e-31 / 1.4e-31 | 1.3e-31 | 1.6e-30 | 1.1e-30 | 4.7e-31 / 1.3e-31 / 8.4e-32 |

[fig-read], PDF p. 17 (Fe) and PDF p. 19 (Mo). Fe radiates 3-10 times more than C or O per ion at 5-50 eV. The
paper's conclusion is that Fe radiates over 20 times more than O even at a few eV for n_eτ ≲ 10¹⁸ (PDF p. 22).

### 3.7 Qualitative results (PDF p. 20, prose read from text; PDF p. 22, conclusions)

- The further from equilibrium (small n_eτ), the flatter P(T_e). The strong drop above the first radiation peak
  disappears.
- For low-Z elements, a time-dependent treatment is needed above the first radiation peak.
- Neutrals have little effect at low T_e or low n_eτ. They matter when both T_e and n_eτ are large.

---

## 4. Comparison with the existing notes

### 4.1 `transport-codes-numerics.md` (Romero was read there from arXiv text)

| Item in the note | Status | Detail |
|---|---|---|
| §2.2 Romero eqs. (13), (17), (22), (23), (27), (31) | **Confirmed** | Same numbers and forms in the journal PDF (PDF p. 4-5). |
| §2.2 `V_B = R I + L_i dI/dt + ½ I dL_i/dt` | **Confirmed** | From (23), with Î = 0. |
| §2.2 branch equation `Σ M_j dI_j/dt + d(L_e I_p)/dt + L_i dI_p/dt + ½ I_p dL_i/dt + R I_p = 0` | **Confirmed** | This is (31) differentiated, or (23) with (72), in Romero's sign convention, with constant M_j. |
| §2.2 `d(L_p I_p)/dt` with energy R "counts ½ I_p dL_i/dt twice" | **Confirmed, with a clearer wording** | It contains I dL_i/dt instead of ½ I dL_i/dt, an excess of ½ I_p dL_i/dt. The size is in §1.7. |
| §2.2 Ejima uses "a resistive flux that is not equal to ∫P_ohm/I dt" | **Contradicted by Romero's attribution** | Romero says his energy-based ψ_R (26) and ψ_ind (27) follow Ejima [3], with a different sign. Ejima itself was not read; the Ejima PDF is still needed to settle this. |
| §2.2 and Recommendation 1: measured `U_loop = U_a + d(L_ext I_p)/dt` plus mutual terms; "compare U_a + L_ext dI_p/dt (plus pickup-loop mutual terms)" | **Correct as written** | U_a + L_e dI_p/dt is the transformer drive V_OH (Felici 7, Romero 72), not the pickup-loop signal. A loop outside measures `V_OH − M_lp dI_p/dt ≈ U_a + μ0R0 ln(b/a) dI_p/dt` plus chamber terms. With ~0.7 μH of M_lp, using V_OH overestimates by about 0.7 V at 1 MA/s (§1.6-1.7). |
| §2.2 ASTRA option 3 is "the closest published template" | **Confirmed and strengthened** | RAPTOR uses the same Robin condition (Felici eq. 7). Its FE implementation is in (A.9)-(A.10). |
| §2.3 `li(3) = 4W_pol/(μ0 I_p² R0)` | **Consistent** | Felici: l_i = 2L_i/(μ0R0). Romero (71) uses the magnetic-axis radius r0 instead of R0 and calls it the ITER standard. |
| §2.3 li(1) definition | **Not covered** | Neither paper defines li(1). |
| §2.3 `li = 2∫(I/I_p)² dx/x`, `L_i = μ0R0 li/2` | **Confirmed** | By cylindrical reduction of Felici (14)-(15) [derived]. |
| §2.1 cylindrical ψ equation and the I(r) substitution | **Confirmed** | By reduction of Felici (2) and (9). |
| §1.2 RAPTOR numerics "from memory, not verified": B-splines, Newton, analytic Jacobians reused for sensitivities | **Confirmed** | Cubic non-periodic B-splines, θ = 1, Newton-Raphson with analytic Jacobian (A.21-A.27), forward sensitivity (45) reusing the factored Jacobian. |
| §1.2 "a mixed implicit scheme" (from search results) | **Refers to the older model** | The mixed implicit-explicit scheme was in RAPTOR ref. [12]. The 2012 paper is fully implicit (PDF p. 4). |
| §1.2 RAPTOR "I_p/V_loop boundary handling" | **Corrected** | The options are I_p (Neumann, eq. 8) or the transformer flux Ψ_OH with L_ext (Robin, eq. 7). There is no direct V_loop Dirichlet option. |
| §4 Sauter F33 on top of Spitzer | **Consistent** | RAPTOR uses σ = c_neo(ρ) σ_Spitzer(T_e), with c_neo from Sauter, computed once and held fixed. |
| §5 θ = 1, Newton with autodiff, fixed iteration count | **Consistent** | This matches RAPTOR. RAPTOR's guide Δt < τ_E/5 gives ≲ 20-50 μs for GOLEM, which is looser than the note's 0.5-2 μs. Keep the smaller step for the cold resistive start-up. |

### 4.2 `atomic-radiation-data.md` (ADAS-based numbers)

| Item in the note | Status | Detail |
|---|---|---|
| §2.1 "Carolan & Piotrowicz … is exactly what radas solves ('refuelled system', loss = 1/ne_tau)" | **Contradicted** | Carolan solve the loss-free rate equations from a neutral start (eq. 2, transport neglected). Their n_eτ_I curves are a **uniform time average** over a fixed residence time τ_I (eqs. 23-28), not an exponential-loss steady state. The two age distributions differ, but the numbers still agree closely (next rows). |
| §2.1 "paywalled, not read" | **Resolved** | Read here. |
| Table 2 C, steady state with residence time vs Carolan Fig. 3(f) | **Confirmed within ~30 %** | n_eτ = 1e16: ADAS 7.1 / 5.8 / 1.8 / 1.2 / 1.2e-32 vs Carolan 9.5 / 7.5 / 1.5 / 1.1 / 1.6e-32 at 10/20/50/100/200 eV. n_eτ = 1e15: ADAS 7.2e-32 / 1.1e-31 / 9.0e-32 / 6.7e-32 / 5.4e-32 vs Carolan ~9.5e-32 / 1.2-1.4e-31 / 1.0e-31 / 6.3e-32 / 4.7e-32. n_eτ = 1e17: ADAS 6.1e-32 / 1.2e-32 / 2.2e-33 / 2.8e-33 / 3.7e-33 vs Carolan ~9.5e-32 / 1.2e-32 / 1.9e-33 / 4.1e-33 / 5.8e-33. |
| Table 2 O vs Carolan Fig. 4(f) | **Confirmed above 10 eV; 2-3× disagreement at 5 eV** | 1e16: ADAS 2.9e-32 / 6.3e-32 / 6.6e-32 / 3.6e-32 / 2.4e-32 vs Carolan 3.4-3.9e-32 / ~7e-32 / 7.9e-32 / 3.8e-32 / 2.1e-32. 1e15 at 50-200 eV: ADAS 1.0 / 1.1 / 0.92e-31 vs Carolan 0.98 / 0.97 / 0.82e-31. At 5 eV, ADAS gives 4.6e-33 vs Carolan 1.0-1.5e-32. |
| Table 1 coronal C and O | **Confirmed in shape; Carolan peaks ~1.5× higher** | C: Carolan peak ~8e-32 at ~8 eV vs ADAS 5.3e-32 at 7 eV. At 20/50/100/200 eV, Carolan gives 6.5e-34 / 3.4e-34 / 1.1e-33 / 3.7e-34 vs ADAS 8.8e-34 / 2.2e-34 / 7.3e-34 / 3.0e-34. O: Carolan peak ~7.8e-32 at ~22 eV vs ADAS 4.8e-32 at 15-20 eV. Agreement is within 1.5× elsewhere. |
| Table 3 C, time-dependent from neutrals vs Carolan Fig. 3(d) | **Confirmed within ~1.5×** | For example, at 20 eV: ADAS 1.3e-31 / 1.1e-31 / 4.4e-32 / 9.0e-34 vs Carolan 1.4e-31 / 1.4e-31 / 3.9e-32 / ~7e-34 for 1e14 to 1e17. At 100 eV, 1e16: ADAS 2.1e-33 vs Carolan 4.2e-33. |
| ⟨Z⟩ of C, "~2-3.5 instead of 4-6" | **Confirmed** | Carolan 3(e), 1e16: 2.0 / 3.1 / 3.8 / 3.9 / 4.2 vs ADAS 2.4 / 3.3 / 3.8 / 3.9 / 4.3. At 1e14, Carolan is ~20 % lower. |
| "Non-coronal effects … remove the drop above the peak" | **Confirmed** | Carolan reach the same conclusion (PDF p. 20, 22). |
| Fe ('89 ADAS) coronal: 1.5e-32 (5 eV), 4.7e-32 (10), 9.2e-32 (50), 1.3e-31 (100), 3.3e-32 (200) | **Contradicted, 3-8×** | Carolan coronal Fe: 1.2e-31 / 2.2e-31 / 3.0e-31 / 3.4e-31 / 1.3e-31. Fe is uncertain by several times at GOLEM temperatures; Carolan used Uchikawa data for Fe I-VII. |
| CX threshold "n0/n_e ≳ 1e-3" (ADAS CCD at 10 eV) vs Carolan "3×10⁻⁶" | **Reconciled [my calc]** | Carolan's σ1v1 = 5.5e-14 q^0.75 m³/s (v = 2e5 m/s) is 1.3e-13 to 1.6e-13 for q = 3-4. That is 10-30× the ADAS thermal CCD at 10 eV (4.1-4.7e-15). So ε ≈ 0.03-0.1 for thermal neutrals, and Carolan's ε n0/n_e = 1e-4 corresponds to n0/n_e of about 1e-3 to 3e-3. Carolan's 3e-6 is a hot-plasma, high-q statement. Carolan also say neutrals matter little at low n_eτ or low T_e. |
| "fitted Lz_peak 1-4e-31 at 12 eV is 2-8× coronal" | **Confirmed and extended** | No C or O curve in Carolan exceeds ~1.4e-31 (C) or ~1.0e-31 (O) at any n_eτ. At 12 eV, C ≈ 1e-31 and O ≈ 5e-32 for n_eτ ≤ 1e16. A fitted 3e-31 cannot be C/O alone at sensible fractions. Fe (2-7e-31 at 10-20 eV for n_eτ ≤ 1e16) or Mo (~1.2e-30) would reach it; this is a hypothesis to test, since GOLEM has a stainless-steel vessel. |

---

## 5. Implementation recipe for GOLEM

### 5.1 Coupling: 1D plasma and lumped circuit

Symbols (SI):

| Symbol | Unit | Meaning |
|---|---|---|
| r ∈ [0, a] | m | minor radius; R0 = 0.40 m, a = 0.085 m |
| I(r,t) | A | enclosed current; I(a) = I_p |
| j = (1/2πr) ∂I/∂r | A m⁻² | toroidal current density |
| η(T_e, Z_eff) | Ω m | Spitzer resistivity × 1/F33 (Sauter or Redl) |
| U(r) = 2πR0 η j | V | local loop voltage; U_a = U(a) |
| L_e = μ0R0(ln(8R0/a) − 2) | H | 0.818 μH [my calc]; Romero L_e, Felici L_ext |
| M_p,k | H | mutual inductance between the plasma and circuit element k (primary, chamber) |
| M_lp | H | mutual inductance between the pickup loop and the plasma; M_l,k between the loop and element k |

1. **Plasma** [Felici (2) reduced; derived]:
   `∂I/∂t = (r/μ0) ∂/∂r[(η/r) ∂I/∂r]`, with I(0) = 0 and I(a) = I_p (an unknown solved with the circuit).
2. **Plasma branch of the circuit** [Felici (7) differentiated = Romero (72) = ASTRA option 3]:
   `Σ_k M_p,k dI_k/dt + L_e dI_p/dt + U_a = 0`.
   Here GOLEM's sign convention gives V_OH = −Σ_k M_p,k dI_k/dt. Solve it in the same implicit step as the I(r)
   and T_e equations.
   - For fixed η, `U_a^{n+1} = U0 + Z·I_p^{n+1}` is linear. Use a bordered (Schur) solve, or include I_p and I_k in
     the Newton state, as RAPTOR does with d_BC and b_BC.
3. **Other circuit elements** (primary, chamber), standard lumped form:
   `U_k(t) = R_k I_k + L_k dI_k/dt + Σ_{m≠k} M_k,m dI_m/dt + M_k,p dI_p/dt`.
4. **Synthetic diagnostic for the pickup loop** [derived, §1.6]:
   `U_loop,sim = −Σ_k M_l,k dI_k/dt − M_lp dI_p/dt`.
   Equivalently, `U_loop,sim = U_a + (L_e − M_lp) dI_p/dt + Σ_k (M_p,k − M_l,k) dI_k/dt`. In the concentric
   large-aspect-ratio limit, L_e − M_lp ≈ μ0R0 ln(b/a). Compare this with the measured U_loop, not V_OH and not U_a.
5. **If a lumped plasma model is kept** (Romero 23 + 72): replace `d(L_p I_p)/dt` with
   `(L_e + L_i) dI_p/dt + ½ I_p dL_i/dt`, where `R_p = P_ohm/I_p²`, `L_i = 2W/I_p²` and
   `W = (μ0R0/2) ∫_0^a I²/r dr`. This removes the ½ I_p dL_i/dt overcount, which is
   `(μ0R0/4) I_p dli/dt ≈ 0.06-0.13 V` and 1-13 % of R_p during the current rise.
6. **Diagnostics to log every step.**
   - Poynting residual (Romero 13/20): `I_p U_a − P_ohm − dW/dt ≈ 0`, with
     `P_ohm = ∫ η j² 2πR0 2πr dr` (Felici 17: P_OH = U j/(2πR0)). Use the same discrete j as the flux.
   - li = 2∫(I/I_p)² dx/x.
   - Optionally, the flux split in GOLEM sign: `ψ_R = ∫ R_p I_p dt` and `ψ_ind = L_i I_p − ½∫ I_p dL_i`
     (Romero 26-27).
7. **Numerics** (Felici §3): θ = 1, fixed-count Newton with a `jacfwd` Jacobian, and forward sensitivities through
   implicit differentiation (eq. 45) for a few fit parameters. Use Δt ≤ τ_E/5 as an upper bound, and the
   sub-microsecond steps of `transport-codes-numerics.md` §5 during the cold start.

### 5.2 Lz(T_e, n_e τ) to use or check against

- **What τ means.** For GOLEM's flat top, use the **residence-time (ensemble-averaged)** values with
  τ = impurity confinement time:
  - either ADAS with exponential loss (`atomic-radiation-data.md` Table 2 and its code);
  - or Carolan Fig. (f) with uniform ages.
  The two agree within about 30 % for C and O above 10 eV.
  For start-up from neutral impurities, use the time-dependent n_e t (Carolan Fig. (d), atomic note Table 3).
- **Check values** for C and O, W m³ (Carolan ensemble Figs. 3(f) and 4(f); ADAS from the atomic note in
  brackets):

  | T_e [eV] | C, 1e15 | C, 1e16 | O, 1e15 | O, 1e16 | C coronal | O coronal |
  |---|---|---|---|---|---|---|
  | 5 | ~3.2e-32 | ~4e-32 [2.6e-32] | 1.0-1.5e-32 [5.3e-33] | 1.0-1.5e-32 [4.6e-33] | 3.9e-32 [2.9e-32] | ~9e-33 [6.4e-33] |
  | 10 | ~9.5e-32 [7.2e-32] | ~9.5e-32 [7.1e-32] | 3.4-3.9e-32 [2.7e-32] | 3.4-3.9e-32 [2.9e-32] | ~3.5e-32 [2.6e-32] | ~3.5e-32 [2.9e-32] |
  | 20 | 1.2-1.4e-31 [1.1e-31] | 7.5e-32 [5.8e-32] | 6.8-7.8e-32 [6.2e-32] | 6.8-7.8e-32 [6.3e-32] | 6.5e-34 [8.8e-34] | ~7e-32 [4.5e-32] |
  | 50 | 1.0e-31 [9.0e-32] | 1.5e-32 [1.8e-32] | ~9.8e-32 [1.0e-31] | 7.9e-32 [6.6e-32] | 3.4e-34 [2.2e-34] | 1.1e-33 [9.7e-34] |
  | 100 | 6.3e-32 [6.7e-32] | 1.1e-32 [1.2e-32] | 9.7e-32 [1.1e-31] | 3.8e-32 [3.6e-32] | 1.1e-33 [7.3e-34] | 5e-34 [4.4e-34] |
  | 200 | 4.7e-32 [5.4e-32] | 1.6e-32 [1.2e-32] | 8.2e-32 [9.2e-32] | 2.1e-32 [2.4e-32] | 3.7e-34 [3.0e-34] | 1.9e-33 [1.4e-33] |

- **Range limit.** GOLEM's n_eτ of 1e13 to 1e16 extends below Carolan's lowest curve (1e14). At 1e13, extrapolate
  toward lower ionization. Carolan's 1e14 ensemble values are a lower bound at T_e ≥ 20 eV and an upper bound at
  ≤ 10 eV. Better, compute it with the ADAS residence-time code in the atomic note.
- **Replace the Gaussian.** Replace the Gaussian Lz (peak at 12 eV) with a 2-D table Lz(T_e, n_eτ) for C and O, and
  test a metal channel (Fe or Mo) if the fitted radiation needs Lz well above 1e-31. Fe is uncertain by 3-8×
  between Carolan and ADAS '89 (§4.2).
- **Z_eff.** Use Z_eff = (n_i + Σ n_I⟨Z²⟩)/n_e with ⟨Z²⟩ ≈ ⟨Z⟩² (Carolan 22). Use the non-coronal ⟨Z⟩ (C: 2.0-4.2
  at 1e16, 10-200 eV), not the fully stripped Z.

## PDFs still needed

- Ejima et al., NF 22 (1982) 1313. Needed to settle whether its resistive flux is the energy-based one (Romero
  says yes).
- Felici et al., NF 51 (2011) 083052 (the original RAPTOR with mixed implicit-explicit integration). Optional.
