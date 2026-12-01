# 1D transport codes, current diffusion, circuit coupling and numerics (for the GOLEM 1D model)

Research note, 2026-12-01. Labels used for equations:

- **[code]**: read from source code. The file path and repository are given.
- **[html]**: read from rendered HTML or MathML documentation.
- **(from text, verify)**: taken from PDF-to-text extraction. Check against the PDF before you rely on it.
- **[derived]**: my own derivation from standard Maxwell/Ohm relations. It is not taken from a source.
- **[my calc]**: a number I computed with a script, using the cited formulas and GOLEM-like inputs.

Commits checked: TORAX `9ce77d6` (v2.0.0, 2026-11-30), https://github.com/google-deepmind/torax. QED.jl `2558468`, https://github.com/ProjectTorreyPines/QED.jl.

---

## 1. Codes

### 1.1 TORAX (Google DeepMind, JAX)

- **Repository and licence.** https://github.com/google-deepmind/torax is Apache-2.0 (`LICENSE`) and version 2.0.0 (`torax/_src/version.py`). Paper: Citrin et al., arXiv:2406.06718 (2024), https://arxiv.org/abs/2406.06718.
- **Equations solved** ([html]; `docs/equation_summary.rst`, rendered at https://torax.readthedocs.io). TORAX solves 1D PDEs in the normalized toroidal-flux coordinate ρ̂ for T_i, T_e, n_e and the poloidal flux ψ. The geometry enters through the coefficients V′, g0 to g3 and F. The ψ equation is

  `16π² σ∥ μ0 ρ̂ Φb²/F² (∂ψ/∂t − ρ̂ Φ̇b/(2Φb) ∂ψ/∂ρ̂) = ∂/∂ρ̂( g2 g3/ρ̂ ∂ψ/∂ρ̂ ) − 8π² V′ μ0 Φb/F² ⟨B·j_ni⟩`.

- **Boundary conditions** ([html] plus [code]). Every equation has zero gradient on the axis. T and n are Dirichlet at ρ̂ = 1. ψ has two options, chosen by `psi_bc_source` (`core_profiles/profile_conditions.py`):
  - **`'I_p'`** (Neumann): `dψ/dρ̂|_LCFS = I_p·16π³μ0Φb/(g2g3/ρ̂·F)` (`physics/psi_calculations.py::calculate_psi_grad_constraint_from_I_p`).
  - **`'v_loop'`** (Dirichlet): `ψ_b(t+dt) = ψ_b(t) + [(1−θ)V(t) + θV(t+dt)]·dt` (`calculate_psi_value_constraint_from_v_loop`). In this mode I_p is an output.
- **No circuit coupling.** TORAX has no circuit, coil or transformer model. A grep for "circuit" in `torax/_src` finds nothing. The only ways to drive the current are a prescribed I_p or a prescribed V_loop.
- **Ohmic power** ([code], `sources/ohmic_heat_source.py`). `P_ohm = σ⟨E·B⟩²/⟨B²⟩`, with `⟨E·B⟩ = F g3/(2π)·ψ̇` taken at fixed toroidal flux. P_ohm therefore comes from ψ̇, which is the local loop voltage, and not from η j². The docstring cites Hinton and Hazeltine (1976) and ASTRA report IPP 5/98, Eq. (44).
- **Conductivity models** ([code]). TORAX offers `sauter` and `redl` (`neoclassical/conductivity/`). The Spitzer value is always multiplied by the trapped-particle factor F33 when `neoclassical_correction=True`. Formulas are in §4.
- **Internal inductance** ([code], `physics/psi_calculations.py::calc_li3`). `li3 = 4 W_pol/(μ0 I_p² R0)`, where W_pol is the volume integral of B_p²/(2μ0).
- **Spatial discretization** ([html], `docs/solver_details.rst`). TORAX uses a finite-volume method on ρ̂. Values sit at cell centres and fluxes at faces, as in FiPy. D and V are evaluated at the faces. A power-law Péclet weighting blends central differencing and upwinding. Ghost cells impose the boundary conditions.
- **Time discretization.** TORAX uses the θ-method, with θ chosen by the user (1 = implicit Euler). All evolved profiles (T_i, T_e, n_e, ψ) are stacked into one block-tridiagonal system, so ψ and T are solved together in each step.
- **Solvers.** There are three options:
  1. Linear: a fixed-point (predictor-corrector) loop. The coefficients are evaluated at iterate k−1, a linear system is solved, and the loop repeats K times or until a residual tolerance is met. An optional backtracking line search is available.
  2. Newton-Raphson: the Jacobian comes from JAX autodiff, with a line search and dt backtracking.
  3. Optimizer-based.
- **Linear algebra** ([code], `torax/_src/tridiagonal.py`). The block-tridiagonal system is solved either densely or with a block Thomas algorithm (`SolverType.THOMAS`, O(N M³)).
- **Precision.** The default is float64: `jax_utils/common.py` reads the `JAX_PRECISION` environment variable (default `'f64'`) and sets `jax_enable_x64`.
- **Stiff transport.** TORAX uses three measures:
  - **Pereverzev-Corrigan term** (`solver/config.py`; defaults `chi_pereverzev=30`, `D_pereverzev=15`). It adds a large diffusion and an equal and opposite convection, so no net flux is added at time t. Reference: Pereverzev and Corrigan, CPC 179 (2008) 579, https://doi.org/10.1016/j.cpc.2008.05.006.
  - **Clipping and smoothing.** χ is clipped to [chi_min, chi_max] and Gaussian-smoothed (`transport_model/transport_model.py`).
  - **Adaptive dt.** `basic_dt = ¾·min(Δρ̂)²/χ_max` and `dt = min(chi_timestep_prefactor·basic_dt, max_dt)`, with a default prefactor of 50 and dt backtracking on failure (`time_step_calculator/config.py`).
- **Differentiability.**
  - Newton-Raphson steps are differentiated implicitly with `jax.lax.custom_root`. The code says this is "only valid at a converged root" (`solver/config.py`).
  - Fixed-point steps with a fixed iteration count use `lax.fori_loop`, which differentiates through the whole loop. The tolerance-terminated branch uses `while_loop` and cannot be differentiated (`solver/jax_fixed_point.py`).
  - The paper presents gradients as the basis for gradient-based optimization and Jacobian-based solvers (arXiv:2406.06718).
- **Transport models in the code** (`transport_model/`): constant/prescribed, critical-gradient, Bohm/gyro-Bohm (§3), QLKNN, QuaLiKiz, TGLF(-NN) and a Pereverzev helper. None was built for start-up or for edge Te of a few eV.

### 1.2 RAPTOR (Felici, EPFL / TU Eindhoven)

- **Papers.**
  - Current-diffusion code for real-time use: Felici et al., NF 51 (2011) 083052, https://doi.org/10.1088/0029-5515/51/8/083052.
  - Predictive version with T_e and nonlinear optimization of actuator trajectories: Felici and Sauter, PPCF 54 (2012) 025002, https://doi.org/10.1088/0741-3335/54/2/025002.
  - T and n with QLKNN: Felici et al., NF 58 (2018) 096006, https://doi.org/10.1088/1741-4326/aac8f0.
- **Access.** RAPTOR is MATLAB code. Access requires a licence agreement, and EPFL says the main repository will be open-sourced later (https://crppwww.epfl.ch/~sauter/raptor/, https://www.epfl.ch/research/domains/swiss-plasma-center/research/theory/codes/raptor/).
- **Numerics.** Search results say RAPTOR uses a finite-element spatial discretization and "a mixed implicit scheme" for stability. From memory, not verified here: it uses B-spline elements, Newton iterations with analytic Jacobians, and the same Jacobians for the sensitivities used in optimization. The 2012 PPCF paper is listed under "PDFs needed" so these points can be checked. TORAX's design follows RAPTOR closely, and Felici is a co-author of TORAX.

### 1.3 ASTRA (Pereverzev and Yushmanov, IPP 5/98, 2002)

OCR copy: https://w3.pppl.gov/~hammett/work/2009/Astra_ocr.pdf. Everything below is (from text, verify). ASTRA offers three edge conditions for ψ (§3.10, §4.4.2):

1. **Prescribed I_p**: `∂ψ/∂ρ|_ρB = (0.4π/G2)·IPL(t)`.
2. **Prescribed loop voltage**: `∂ψ/∂t|_ρB = U_pl,B(t)`. The manual calls this "usually not a good choice of boundary condition", because in ohmic plasmas it "gives rise to a thermal instability". It adds that this instability is slow and easy to stabilize.
3. **External circuit equation**: `d(L_ext I)/dt + U_pl,B = U_ext(t)`. Here U_pl,B is the loop voltage at the plasma edge from the transport solution, and U_ext is the primary voltage. With U_ext = 0 this is a "short-circuited primary coil". The manual says this option "includes the two previous conditions as particular cases".

Option 3 is the closest published template for GOLEM. The plasma enters the circuit only through its edge loop voltage, and the external inductance carries the rest.

### 1.4 Other codes (brief)

- **JETTO/JINTRAC.** JET suite (Romanelli et al., Plasma Fusion Res. 9 (2014) 3403023, https://doi.org/10.1585/pfr.9.3403023). It is the reference implementation of the mixed Bohm/gyro-Bohm model (§3).
- **CRONOS and METIS** (CEA).
  - CRONOS: Artaud et al., NF 50 (2010) 043001, https://doi.org/10.1088/0029-5515/50/4/043001.
  - METIS: Artaud et al., NF 58 (2018) 105001, https://doi.org/10.1088/1741-4326/aad5b1. METIS is a fast scenario tool that combines 0D scalings with 1D current diffusion. It is not a template for a profile-resolved energy equation.
- **FUSE.jl and QED.jl** (General Atomics / Project Torrey Pines, Julia, Apache-2.0). FUSE: Meneghini et al., arXiv:2409.05894, https://arxiv.org/abs/2409.05894. Its current-diffusion module, QED.jl, has the only monolithic plasma-plus-coil-circuit solve I found in open code ([code], `src/coupled.jl`):
  - The coefficients of the rotational transform (finite elements) and the coil currents I_c form one θ-implicit linear system.
  - The coil block is `M_cc/Δt + θ R_c`.
  - The plasma edge row is a lumped equation `γ(L_p/Δt + θR_p)·ι_edge + Σ M_pc I_c/Δt = V_ni + …`, with off-diagonal blocks `M_pc/Δt` and `θ dM_pc/dt`.
  - The matrix is inverted once, before the time loop.
  - Uncoupled runs (`src/diffuse.jl`) accept `Vedge` or `Ip` as the boundary condition.
- **TSC** (Jardin, Pomphrey, DeLucia, J. Comput. Phys. 66 (1986) 481, https://doi.org/10.1016/0021-9991(86)90077-X). The classic transport code coupled to coil circuits and a free-boundary equilibrium. I did not read its code.
- **TRANSP.** The PPPL interpretive code. Its relevance here is the interpretive current diffusion driven by a measured V_loop or I_p. I did not check it in detail.
- **PROCESS** (UKAEA systems code). Not relevant to dynamics. Its documentation states the li(3) definition (§2.3) (https://ukaea.github.io/PROCESS/physics-models/plasma_current/plasma_inductance).
- **Small ohmic devices.** I found no open 1D code dedicated to them.
  - ASTRA is the usual tool. Examples include ohmic ASDEX Upgrade and Globus-M runs, with edge T set at the separatrix and sometimes coupled to B2SOLPS (search results: https://pure.mpg.de/pubman/item/item_3277786_4/component/file_3277818/IPP%202021-02.pdf).
  - The canonical-profile transport model has been applied with ASTRA to T-10, COMPASS and T-15MD ohmic plasmas (EPS 2018 P5.1088, https://lac913.epfl.ch/epsppd3/2018/pdf/P5.1088.pdf; Kasyanova et al., Plasma Phys. Rep. 50 (2024) 322, https://doi.org/10.1134/S1063780X24600208).
  - The 0D start-up codes (DYON and others) are covered in `burnthrough-startup.md`.

---

## 2. Current diffusion and circuit coupling

### 2.1 Cylindrical / large-aspect-ratio equations [derived]

Define `ψ = −2πR0 A_z`. Then `U(r) ≡ 2πR0 E_z = ∂ψ/∂t` and `∂ψ/∂r = 2πR0 B_θ`. Ohm's law `E = η j` and Ampère's law give

`∂ψ/∂t = (η/μ0)(1/r) ∂/∂r( r ∂ψ/∂r )`  (plus `−2πR0 η j_ni` if there is non-inductive current).

The boundary conditions are:

- `∂ψ/∂r|0 = 0` on the axis.
- At r = a, either `∂ψ/∂r|a = μ0R0 I_p/a` (Neumann, prescribed I_p) or `∂ψ/∂t|a = U_a` (Dirichlet, prescribed V_loop).

GOLEM's enclosed-current form, `∂I/∂t = (r/μ0) ∂/∂r[(η/r) ∂I/∂r]` with `I(0)=0` and `I(a)=I_p`, is the same equation under the substitution `I(r) = (r/(μ0R0)) ∂ψ/∂r`. In that form the I_p condition becomes Dirichlet. Both forms match the TORAX ψ equation in the limit of circular cross-section, large aspect ratio and fixed Φb.

### 2.2 Energy-consistent coupling (Poynting) — the key point

Romero et al. 2010 derive the tokamak Poynting theorem: Romero et al., "Plasma internal inductance dynamics in a tokamak", NF 50 (2010) 115002, https://doi.org/10.1088/0029-5515/50/11/115002, arXiv:1009.1984. All of the following is (from text, verify), with equation numbers from the arXiv version:

- Eq. (13), Poynting: `dW/dt + ∫ jV dS = V_B I`.
- Eq. (17): resistance `R = ∫η j² dS / I²`.
- Eq. (22): `L_i = 2W/I²`.
- Eq. (23): `V_B = V_R + (1/I) d(½ L_i I²)/dt`. Hence `V_B = R I + L_i dI/dt + ½ I dL_i/dt`.
- Eq. (27): the inductive flux `ψ_ind = −L_i I + ∫ ½ I (dL_i/dt) dt`.
- Eq. (31), transformer equation with `L_p = L_e + L_i`: `(L_e + L_i) I + Σ M_j I_j = ψ_R + ∫ ½ I dL_i/dt dt`.

So when the plasma resistance is defined by energy (R = P_ohm/I_p², which is GOLEM's choice), the consistent plasma-branch equation is

`Σ M_j dI_j/dt + d(L_e I_p)/dt + L_i dI_p/dt + ½ I_p dL_i/dt + R I_p = 0`

(sign conventions vary). Writing `d(L_p I_p)/dt` with `L_p = L_e + L_i` together with `R = P_ohm/I_p²` counts `½ I_p dL_i/dt` twice. That term is not small in GOLEM, because li changes a lot during current penetration. The flux definition (Ejima et al., NF 22 (1982) 1313, https://doi.org/10.1088/0029-5515/22/10/006) uses `d(L I)/dt` with a resistive flux that is not equal to `∫P_ohm/I dt`. The two definitions should not be mixed. External inductance: Hirshman and Neilson, Phys. Fluids 29 (1986) 790, https://doi.org/10.1063/1.865934.

A cleaner coupling needs neither R nor li. Use ASTRA option 3 (§1.3):

`(primary/chamber mutual terms) + d(L_ext I_p)/dt + U_a = 0`, with `U_a = 2πR0 η(a) j(a)` taken from the 1D solution.

This is exact for a fixed boundary. Poynting is then built in, because `I_p U_a = P_ohm + d(½L_i I_p²)/dt` follows from the PDE itself. The loop voltage measured outside the plasma is `U_loop = U_a + d(L_ext I_p)/dt` plus any mutual terms between the pickup loop and the plasma. It is not `U_a` alone. Here `L_ext = μ0R0(ln(8R0/a) − 2)` is the large-aspect-ratio value. R, li and L_p then become diagnostics.

### 2.3 Definitions of li

- li(3) = `2V⟨B_p²⟩/(μ0² I_p² R0)` ([html], PROCESS docs) = `4W_pol/(μ0 I_p² R0)` ([code], TORAX `calc_li3`).
- li(1) = `⟨B_p²⟩_V / B_p(a)²`, with B_p(a) the mean edge poloidal field ([html], PROCESS docs, "generally agreed definition").
- For a circular large-aspect-ratio plasma, all definitions reduce to `li = 2∫0^1 (I(x)/I_p)² dx/x` with x = r/a, and `L_i = μ0R0 li/2` [derived].

---

## 3. Transport models for ohmic L-mode in small tokamaks

- **Alcator / neo-Alcator.** χ_e ∝ 1/n, so τ_E ∝ n. The original observation is Gaudreau et al., PRL 39 (1977) 1266, https://doi.org/10.1103/PhysRevLett.39.1266.
  - A 2020 review of ohmic confinement gives neo-Alcator as `τ ≈ 70·n20·q(a)·√κ·a·R²` ms, with SI lengths (secondary source via search, verify: https://fapp.ucsd.edu/2020-Rice-Understanding-LOC-SOC-phenomenology-in-tokamaks-ACCTMS.pdf).
  - Above a saturation density the scaling saturates. Romanelli, Tang and White link the linear regime to dissipative trapped-electron modes (NF 26 (1986) 1515, https://www.osti.gov/biblio/6022305).
  - GOLEM check [my calc]: n20 = 0.05, a = 0.085 m, R = 0.4 m, q(a) ≈ 5 gives about 240 µs. That is the same order as the 50–150 µs quoted for GOLEM and is a useful sanity prior.
- **Coppi-Mazzucato, Coppi-Tang and profile consistency.**
  - Coppi and Mazzucato, Phys. Lett. A 71 (1979) 337, https://doi.org/10.1016/0375-9601(79)90071-9.
  - Coppi, Phys. Lett. A 128 (1988) 193, "Profile consistency: global and nonlinear transport", https://doi.org/10.1016/0375-9601(88)90908-5.
  - Tang, NF 26 (1986) 1605, https://doi.org/10.1088/0029-5515/26/12/003. Its χ_e is built to satisfy global constraints on the j and T_e profiles (abstract).
  - The common idea is that T_e(r) follows a "consistent" shape tied to the current profile, roughly T_e^{3/2} ∝ j for an ohmic plasma. The local χ_e then follows from power balance and is not a free function.
- **Canonical profiles** (Dnestrovskij). Critical gradients come from a canonical current-density profile. The model is validated in ohmic T-10, COMPASS and T-15MD plasmas (references in §1.4). This is the natural physics answer for a small ohmic device where only I_p and U_loop are measured.
- **Mixed Bohm/gyro-Bohm (JET).**
  - Original papers: Erba et al., PPCF 39 (1997) 261. Earlier model: Cherubini et al., PPCF 38 (1996) 1421, https://doi.org/10.1088/0741-3335/38/8/048.
  - Bohm term ([html], alt text of the image formulas at https://w3.pppl.gov/ntcc/JETTO/mixed_Bohm_gyro_Bohm/node2.html): `χ_B = α_B (cT_e/eB) (L*_pe)^-1 q² ⟨L*_Te⟩^-1`. The edge factor is `⟨L*_Te⟩^-1 = (T_e(0.8) − T_e(1))/T_e(1)`.
  - TORAX version ([code], `transport_model/bohm_gyrobohm.py`, following Tholerus et al., NF 64 (2024) 106030, https://doi.org/10.1088/1741-4326/ad6ea2):
    - `χ_e,B = r_mid q² /(e B0 n_e) · (|∇n_e| T_e + |∇T_e| n_e)·keV/ρ_b`
    - `χ_e,gB = √(A/2) √T_e[eV] |∇T_e[eV]| / B0² / ρ_b`
    - `χ_i,B = 2χ_e,B` and `χ_i,gB = ½χ_e,gB`, each with a calibration coefficient.
  - The q² factor alone makes χ rise strongly toward the edge. With q(a)/q(0) of about 3–5, that is a factor of 10–25.
- **Rebut-Lallia-Watkins.** A critical-T_e-gradient model with χ switched on above `∇T_c`. It matches ohmic Alcator C central T_e fairly well (https://www.osti.gov/biblio/6605111). It fits power-scan scaling poorly (PPPL-3241, https://bp-pub.pppl.gov/pub_report//1997/PPPL-3241.pdf).
- **Shape of χ_e(r).** All the models above give χ_e rising outward, whether through q², the profile-consistency constraint or a growing gradient drive. GOLEM's fitted `1 + c(r/a)²` with c ≈ 7–8 (edge/centre ratio about 8–9) is therefore physically plausible. It is not evidence of anything specific, though, because I_p and U_loop alone cannot fix the shape (see Recommendations).
- **Edge boundary.**
  - Codes set Dirichlet T and n at the LCFS or separatrix (TORAX, ASTRA §3.9). Some ASTRA ohmic runs tie T_e,edge inversely to n_e,edge when edge measurements are poor (search summary of an IPP report, see §1.4).
  - For small limiter tokamaks, the measured limiter-radius T_e is a few to about 20 eV. Use the GOLEM probe data compiled in `small-tokamaks.md` rather than a fixed 3 eV.
  - η(a) ∝ T_e(a)^-1.5 sets how much current the edge carries, which directly controls li and U_a.

---

## 4. Neoclassical resistivity

All formulas in this section are [code], from the TORAX `torax/_src/neoclassical/` and `geometry/` directories. T_e is in eV. They match Sauter et al., Phys. Plasmas 6 (1999) 2834, https://doi.org/10.1063/1.873240 (erratum https://doi.org/10.1063/1.1517052), and Redl et al., Phys. Plasmas 28 (2021) 022502, https://doi.org/10.1063/5.0012664, as cited in the code.

- **Spitzer** (Sauter Eq. 18a; `formulas/formulas.py`): `σ_Sp = 1.9012e4 · T_e^{1.5} / (Z_eff · N(Z) · lnΛ_e)`, with `N(Z) = 0.58 + 0.74/(0.76 + Z_eff)` (S/m).
  - The factor Z·N(Z) is 1.00, 1.70, 2.33 and 2.94 for Z = 1, 2, 3 and 4 [my calc]. Resistivity is **not** linear in Z_eff.
  - A model that uses η ∝ Z_eff gives a different fitted Z_eff from one that uses Z·N(Z).
- **Coulomb logarithm** (`physics/collisions.py`, Wesson p. 727): `lnΛ_e = 31.3 − 0.5 ln n_e + ln T_e`. This is the high-T_e form. For T_e below about 10 eV, the NRL Formulary uses a different branch (from memory, verify).
- **Collisionality** (Sauter Eq. 18b): `ν*_e = 6.921e-18 · q R n_e Z_eff lnΛ_e / (T_e² ε^{1.5})`.
- **Trapped fraction** (Sauter, FED 112 (2016) 633, Eqs. 33–34; `geometry/trapped_fraction.py`): `ε_eff = 0.67(1 − 1.4|δ|δ)ε` and `f_t = 1 − √((1−ε)/(1+ε)) (1 − ε_eff)/(1 + 2√ε_eff)`.
- **Sauter F33** (Eqs. 13a and 13b; `formulas/sauter.py::calculate_L33`):
  - `f33 = f_t / (1 + (0.55 − 0.1f_t)√ν* + 0.45(1 − f_t) ν*/Z^{1.5})`
  - `F33 = 1 − (1 + 0.36/Z) f33 + (0.59/Z) f33² − (0.23/Z) f33³`
- **Redl F33** (Eqs. 17 and 18; `formulas/redl.py`):
  - `f33 = f_t / (1 + 0.25(1 − 0.7f_t)√ν*(1 + 0.45√(Z−1)) + 0.61(1 − 0.41f_t) ν*/√Z)`
  - `F33 = 1 − (1 + 0.21/Z) f33 + (0.54/Z) f33² − (0.33/Z) f33³`
- **Neoclassical conductivity**: `σ_neo = σ_Sp·F33`.
- **Hirshman, Hawryluk and Birge**, NF 17 (1977) 611, https://doi.org/10.1088/0029-5515/17/3/016. This is the older fit. I did not find it in code, so its formula is not reproduced here.

**Does it matter for GOLEM?** [my calc] I used parabolic-like profiles with R0 = 0.40 m, a = 0.085 m, B = 0.4 T and I_p = 6 kA, which gives q(a) ≈ 4.9.

- **Case T_e0 = 100 eV, n_e0 = 5e18 m⁻³, Z_eff = 2.** ν* = 27, 8, 6, 16, 99 at r/a = 0.1, 0.25, 0.5, 0.75, 0.9. F33 (Sauter) = 0.96, 0.88, 0.81, 0.85, 0.95. F33 (Redl) = 0.98, 0.92, 0.87, 0.92, 0.98.
- **Case T_e0 = 150 eV, n_e0 = 3e18 m⁻³.** ν* falls to about 1.7 at mid-radius. F33 = 0.72 (Sauter) or 0.75 (Redl).
- **Case T_e0 = 50 eV.** F33 stays above 0.90 everywhere.

So GOLEM is in the plateau to collisional regime, with ν* of about 2–100. Because ε reaches 0.2 at the edge, f_t is large (0.46 at r/a = 0.5), even though collisions partly suppress trapping. The trapped-particle correction **raises resistance by about 5–30%** in the current-carrying region. Sauter and Redl differ by up to 5–8 percentage points at ν* of a few, and Redl is closer to Spitzer. The correction is the same size as the Z_eff error bars, so it changes the fitted Z_eff. A Spitzer-only fit puts the missing resistance into Z_eff.

---

## 5. Numerics for stiff 1D transport with a cold, resistive start-up

**Stiffness estimates** [my calc]:

- **Current diffusion at the cold edge.** At T_e = 3 eV, Z = 2 and lnΛ ≈ 7, Spitzer gives σ ≈ 1.4e4 S/m. Then τ_R = μ0 a²/η ≈ 130 µs over the whole minor radius and about 0.08 µs per cell with 40 cells.
- **Current diffusion in the hot core.** At 100 eV, τ_R ≈ 12 ms.
- **Heat transport.** With τ_E ≈ 100 µs, χ is about 10 m²/s and about 100 m²/s at the edge for c = 8. The explicit limit Δr²/(2χ) is then about 20 ns.

Explicit time stepping is therefore not an option for either equation.

1. **Implicit θ-method on a conservative finite-volume grid** (TORAX, ASTRA, RAPTOR all use it). Use θ = 1 for robustness during start-up. θ = 0.5 is second-order but rings when η changes by 100× across the profile. TORAX lets the user choose θ.
2. **Nonlinear coupling** through η(T_e), χ(T, ∇T), P_ohm = ηj² and the radiation term n² L_z(T).
   - Picard iteration (TORAX "linear" solver) with a fixed K = 2–4 is cheap and can be differentiated through `fori_loop`.
   - Newton with an autodiff Jacobian is more robust when the radiation sink is steep (TORAX Newton-Raphson with a line search).
   - Solve ψ (or I) and T_e in one block-tridiagonal system, as TORAX does, rather than operator-splitting them. Splitting misses the electro-thermal feedback that ASTRA warns about for V-driven ohmic plasmas.
3. **Positivity.**
   - The implicit diffusion matrix is an M-matrix, so linear diffusion with non-negative sources preserves T > 0.
   - Sinks (radiation, ionization) can still drive T negative. Linearize each sink as `S = S_c + S_p T^{n+1}` with `S_p ≤ 0`, i.e. write the sink as `−k(T^n)·T^{n+1}`. This is the standard Patankar source linearization (Patankar 1980, *Numerical Heat Transfer and Fluid Flow*, a book).
   - Also floor T at about 1 eV, and in the coefficients only.
4. **Stiff χ.** Options are the Pereverzev-Corrigan term (CPC 2008) and clipping and smoothing χ as TORAX does. A prescribed χ(r) shape is not stiff in the critical-gradient sense, so the Pereverzev term only becomes necessary if a critical-gradient or Bohm model with |∇T| dependence is adopted.
5. **Circuit coupling inside the implicit step.**
   - Treat I_p as an extra unknown in the same linear system, as QED.jl `coupled.jl` does and as ASTRA's circuit condition implies. For a fixed η the 1D solve is linear in the boundary value, so `U_a^{n+1} = U_0 + Z·I_p^{n+1}`.
   - Z can be found from two tridiagonal solves (superposition) or from a bordered-matrix (Schur complement) solve. Substitute it into the implicit circuit equations.
   - The alternative is to lag the plasma R and L by one step. That is unstable or inaccurate when η changes on the 0.1–10 µs scale of the cold phase.
   - When the iron core saturates, the circuit itself becomes stiff, so do not lag the coupling.
6. **Energy diagnostic.** Semi-discrete conservation holds if `P_ohm = Σ η_c j_c² dV_c` uses the same `j_c = ΔI/(2πr_cΔr)` as the flux. Then `I_p U_a − P_ohm − dW_mag/dt = 0` up to the time-discretization error [derived; verify on your grid]. Track this residual each step as a test.
7. **JAX port.**
   - Use float64; TORAX defaults to it.
   - Use `lax.scan` over a fixed dt of about 0.5–2 µs, which is 10⁴–10⁵ steps for 20–60 ms. Use `jax.checkpoint` to bound memory for reverse-mode gradients.
   - Use a fixed number of Picard or Newton iterations per step, because `while_loop` is not reverse-differentiable (TORAX code comment).
   - For the tridiagonal solve, use `jax.lax.linalg.tridiagonal_solve(dl, d, du, b)` (https://docs.jax.dev/en/latest/_autosummary/jax.lax.linalg.tridiagonal_solve.html) or a custom Thomas `lax.scan` like TORAX's `thomas_solve`. Check gradient support in your JAX version, since the docs page does not mention it.
   - Avoid branches that depend on the data. Use `jnp.where` and smooth floors such as softplus, as TORAX does with `sqrt_with_zero_gradient_at_zero` to avoid NaN gradients.

---

## Recommendations for the GOLEM model (prioritized)

1. **Fix the circuit-plasma coupling (highest priority).**
   - Replace "R = P_ohm/I_p², L = L_ext + μ0R0 li/2, d(L I_p)/dt" with ASTRA-style boundary coupling: the plasma branch sees `d(L_ext I_p)/dt + U_a`, with `U_a = 2πR0 η(a) j(a)` from the 1D solve, and I_p is solved implicitly with the circuit (§2.2, §5.5).
   - If the lumped form must stay, use `L dI_p/dt + ½ I_p dL_i/dt + I_p dL_ext/dt` (Romero Eq. 23). Do not use `d(L I_p)/dt`.
   - Compare simulated `U_a + L_ext dI_p/dt` (plus pickup-loop mutual terms) against the measured U_loop. Do not compare U_a alone.
2. **Use the Sauter (or Redl) neoclassical conductivity with the Spitzer N(Z) factor** (§4, formulas checked in code).
   - At GOLEM ν* (about 2–100) it changes R_p by about 5–30% and directly shifts the fitted Z_eff.
   - Keep Redl versus Sauter as a model-uncertainty bound.
   - Use a low-T_e Coulomb logarithm below about 10 eV.
3. **Reduce the degeneracy between χ shape and Z_eff.**
   - I_p(t) and U_loop(t) mainly constrain two numbers per time, R_p and d(L_i I_p)/dt. They cannot separately fix Z_eff, the χ amplitude and c.
   - Replace the free `c` by a physics-shaped χ, for example χ ∝ q² (Bohm-like; q² already gives an edge/centre ratio of about 10–25), or a canonical-profile or profile-consistency constraint. Then fit only the amplitude.
   - Add priors: neo-Alcator τ_E (about 0.24 ms estimated for GOLEM), measured edge T_e, and the spectroscopic or bolometric Z_eff range from the other notes.
4. **Change how χ is normalized.** For constant χ in a cylinder, the slowest-mode decay time is a²/(3.85χ), while the steady-state W/P with uniform heating is a²/(5.33χ) [derived, verify]. Matching the slowest mode to a τ_E scaling therefore gives a steady-state τ_E of about 0.7× the target, and less with peaked ohmic heating. Normalize instead on the running τ_E = W/(P_ohm − dW/dt − P_rad), or fit the amplitude directly.
5. **Edge boundary.** Make T_e(a) an input from GOLEM probe data (§3; `small-tokamaks.md`), probably 5–20 eV, and test sensitivity. η(a) ∝ T_e(a)^-1.5 controls the edge current, li and U_a.
6. **Numerics.**
   - θ = 1 implicit finite volume, with T_e and I (or ψ) in one block-tridiagonal system.
   - 2–4 Picard iterations, Patankar-linearized sinks and float64.
   - Fixed dt in `lax.scan` with checkpointing, with I_p (and the circuit currents) solved inside the same step.
   - The ψ form (TORAX) and the I(r) form are equivalent. Keep the I form if it is already written: it makes the I_p condition Dirichlet and gives U_a directly from E at the last face.
7. **Diagnostics.**
   - Log the Poynting residual `I_p U_a − P_ohm − dW_mag/dt` every step.
   - Log li = 2∫(I/I_p)² dx/x.
   - Log ν*(r) and F33(r) to confirm which regime the plasma is in.

---

## PDFs needed

1. **Felici and Sauter**, "Non-linear model-based optimization of actuator trajectories for tokamak plasma profiles", PPCF 54 (2012) 025002, https://doi.org/10.1088/0741-3335/54/2/025002. Needed to confirm RAPTOR's finite-element, Newton and analytic-Jacobian numerics, its T_e equation, and its I_p/V_loop boundary handling.
2. **Erba et al.**, PPCF 39 (1997) 261 (JET Bohm/gyro-Bohm). Needed for the exact coefficients and the edge factor.
3. **Hirshman, Hawryluk and Birge**, "Neoclassical conductivity of a tokamak plasma", NF 17 (1977) 611, https://doi.org/10.1088/0029-5515/17/3/016. Needed for the alternative to Sauter's F33.
4. **Ejima et al.**, "Volt-second analysis and consumption in Doublet III plasmas", NF 22 (1982) 1313, https://doi.org/10.1088/0029-5515/22/10/006. Needed for the flux-based (as opposed to energy-based) resistive voltage definition.
5. **Dnestrovskij et al.**, canonical-profile model, Plasma Phys. Rep. 28 (2002), https://doi.org/10.1134/1.1520282, and Kasyanova et al. 2024, https://doi.org/10.1134/S1063780X24600208. Needed for the χ_e formulas for ohmic plasmas.
6. **Romero et al.**, NF 50 (2010) 115002. The arXiv version was read. Check Eqs. (13), (23), (27) and (31) against the journal PDF.
7. **Pereverzev and Yushmanov**, ASTRA IPP 5/98. The OCR copy was read. Check Eqs. (72)–(74) and §4.4.2 against a clean scan.
