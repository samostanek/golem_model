# Small ohmic tokamaks: published numbers to use as priors for the GOLEM discharge model

Scope: what is published on GOLEM, its predecessor CASTOR (TM-1-MH), and comparable small ohmic tokamaks, about Te, ne, Zeff, edge Te, plasma radius and position, ramp-up and li, runaways, and start-up failure. Compiled 2026-12-01. Every number has a source. Text marked "(from text, verify)" was taken from PDF-to-text extraction and may be garbled. Text marked "(snippet, verify)" comes from an abstract or search snippet whose full text I could not open. Text marked "(our estimate)" is my own arithmetic, not a published value.

---

## 1. GOLEM

### 1.1 Machine and "typical" parameters as the GOLEM team publishes them

| Quantity | Value | Source |
|---|---|---|
| R0, vessel radius b, limiter radius a | 0.4 m, 0.1 m, 0.085 m (Mo poloidal limiter, stainless-steel vessel) | Svoboda et al. 2016, J. Phys. Conf. Ser. 768 012002, https://doi.org/10.1088/1742-6596/768/1/012002 |
| Bt, Te0, ne, pulse | Bt ≤ 0.5 T; "central electron temperature is less than 100 eV"; max line-averaged ne ~1e19 m^-3; pulse up to ~18 ms | same |
| Table of "main parameters" | Ip < 8 kA; ne ≈ (0.2–3)e19 m^-3; **Zeff ≈ 2.5**; Te < 100 eV; pulse < 25 ms; **τE < 50 µs** | Siusko et al. 2021, Ukr. J. Phys. 66(3) 231, https://ujp.bitp.kiev.ua/index.php/ujp/article/view/2020180 |
| Typical ranges | Bt < 0.8 T; Ip < 14 kA; Te < 0.1 keV; q = 3–10; ne = 1e18–1e19 m^-3; E_T = 1.5–3 V/m; Dreicer field E_D = 5–25 V/m | Tunkl et al. 2026, PPCF 68 075004 (open access), https://doi.org/10.1088/1361-6587/ae7e23 |
| Ip, Te0, ne (He transport-barrier paper) | Ip max 5 kA; "Typical core electron temperature is 100 eV"; line-averaged ne up to 3e19 m^-3 | Macha et al. 2023, Nucl. Fusion 63 104003 (open access), https://doi.org/10.1088/1741-4326/acf1af |

Notes:
- None of these Te0 values is a measurement. The GOLEM papers give no Thomson, ECE or SXR Te profile. The GOLEM shot pages compute Te0 from Spitzer resistivity (e.g. the shot-22813 analysis page labels its Te "after calibration made from Spitzer resistivity", https://golem.fjfi.cvut.cz/shots/22813/analysis/Radiation/1212Impurities_TO.ON/04_Details.php). So "Te0 < 100 eV" and "Zeff ≈ 2.5" are conventions that go together, not independent facts.
- Published ne_max differs: ~1e19 (Svoboda 2016) and 3e19 (Macha 2023, which cites Svoboda 2016). Use 1e18–1e19 as typical and 3e19 as the upper bound.

### 1.2 A documented "good" hydrogen shot

Shot #29871 (Siusko 2021, link above): p = 8 mPa requested (7.88 mPa measured), U_Bt = 1300 V, U_CD = 500 V, Bt-to-E_t trigger delay 0.5 ms. Plasma lasted 16.6 ms (7.6–24.2 ms), Ip max ~6 kA, Te0 (Spitzer) up to 80 eV, q(a) slightly above 3, max line-averaged ne 8e18 m^-3. This is a useful single-shot benchmark for the 0D/1D model in the same parameter range as the target shots.

### 1.3 Edge Te and ne at and inside the limiter (probe data)

| Measurement | Result | Source |
|---|---|---|
| Swept Langmuir probe (W pins), first-derivative EEDF method, H2, t = 21 ms | Maxwellian, **Te = 7.5–9 eV in the limiter region**; inside the LCFS **bi-Maxwellian: cold group ~4 eV (majority, ±10 %) plus thermal group ~14 eV (±25 %)**; Maxwellian again in the limiter shadow | Dimitrova et al. 2024, PPCF 66 075022, https://doi.org/10.1088/1361-6587/ad5377 |
| Same, He, t = 13 ms | Te = 5–7 eV everywhere, Maxwellian; separate He probe test reached 15 eV at the deepest position | same |
| Rake probe geometry | 16 Mo tips 2.5 mm apart; LP1 at r = 70 mm; LP7 at r = 85 mm = limiter radius | Svoboda 2016 |
| Combined ball-pen + Langmuir probe (He) | Calibration coefficient α = (Φ − U_fl)/Te = 2.0 ± 0.2 for 0.16 < Bt < 0.26 T; Te gradient at the LCFS rises from ~0.4 to ~1.1 (units as in the paper; from text, verify) during a spontaneous edge barrier; ohmic input 11.2 ± 0.8 kW at 9.5–10 ms | Macha 2023 |
| 2025 EPS contribution | Probe edge Te "up to about 10 eV", against ~40 eV in the core from spectroscopy and Spitzer (snippet, verify) | EPS 2025 P4_181, https://lac913.epfl.ch/epsppd3/2025/html/PDF/P4_181.pdf (blocked by bot protection, not read) |

Dimitrova et al. 2024 says that He discharges are shorter because they are "more sensitive to impurities" (paraphrase; cites their earlier conditioning work).

### 1.4 Plasma position and effective radius

This is the most important published fact for the plasma-radius unknown:
- Without position feedback, "the plasma occupies only a small part of the discharge chamber". It touches the limiter on the upper high-field side. The innermost rake pin, at **r = 45–80 mm**, is "always outside" the LCFS (Nanobashvili et al. 2025, arXiv:2502.10191, https://arxiv.org/abs/2502.10191; Ip ~6 kA, Bt ~0.45 T, 15–16 ms). So the LCFS radius can be **well below 45–60 mm**, not 85 mm.
- "The plasma column is touching the limiter on the high field side, which is typical for the tokamak GOLEM discharge". Position changes in that reproducible series were ~1 mm (Macha 2023).
- Svoboda 2016 attributes drifts of the mean floating potential to vertical and radial movement of the column, because GOLEM has no position feedback.
- Pokorný (SOČ 2023, abstract in https://golem.fjfi.cvut.cz/wiki/root/bibtex/extracts/AllWithAbstracts/docum.txt): Mirnov coils and the fast camera mostly agree. The camera sees light ~1 mm beyond the true boundary. Mirnov coils are recommended for position. The NICE equilibrium code was set up for GOLEM (Pokorný et al. 2023).
- Kubincová (BP 2021, same abstract file): measured the **shell (vessel) time constant 15.46 ms**. This matters for eddy currents during ramp-up.

### 1.5 Breakdown and start-up on GOLEM

From Siusko 2021 (55 shots, #29859–#29913, H2, U_Bt = 1300 V, U_CD = 500 V, p = 6–14 mPa requested):
- Conditioning before the session: vessel heated to ~180 °C for 60 min, then He glow discharge for 30 min. Base pressure 1e-4–1e-3 Pa.
- Breakdown is defined as the point where the plasma resistance U_loop/I_p falls below the vessel resistance, "∼10 mΩ". A later passage uses R_vessel = 0.001 Ω (inconsistent within the paper; verify).
- Discharge duration falls as the Bt-to-E_t delay grows. Optimum pressure is 7–11 mPa. Duration drops sharply at the lowest pressures at ~5 ms delay. For delays > 2 ms the breakdown voltage "has a much wider spread and has unpredictable values". Best performance is at delay 0–1 ms and p = 7–9 mPa.
- Avalanche analysis: ionisation time τ_ion ~30–40 µs, but the current rise during the avalanche has τ_a > 1 ms. The authors attribute the gap to fast losses: stray perpendicular fields polarise the plasma, giving E_perp ≈ E_tor·B_tor/B_perp and τ_loss ≈ a_lim·B_perp/E_tor (from text, verify). τ_a grows linearly with the delay, i.e. with Bt at breakdown. They take this to mean that the TF stray field matters, together with the vessel-current field and the iron-core field, which they cannot estimate. Townsend coefficient used: α = A·p·exp(−B·p/E) with A = 3.75, B = 99 for H2 (from text, verify).
- Svoboda 2016: breakdown loop voltage 5.8 V (H2) and 4.7 V (He) at Bt = 0.052 T. He shots were ~2.5 ms shorter, with lower Ip (0.97 kA He against 2.5 kA H). Glow discharge cleaning in the same gas was done before each campaign.
- Sari (BP 2024, 80 shots, abstract in the GOLEM bibliography): optimum 7–15 mPa, giving durations of 11.6–13.6 ms and Ip,max = 2.6–3.8 kA. Raising U_CD raises the breakdown voltage, the duration and Ip,max.
- Stockel et al. 2019, J. Fusion Energy 38 253 (abstract only): unconditioned and conditioned sessions were compared (inductive vessel heating plus glow discharge). Conditioning gave "noticeable increase of discharge duration, and of the electron temperature". https://doi.org/10.1007/s10894-019-00215-7 (paywalled)

### 1.6 Impurities, radiation, runaways

- Impurities seen spectroscopically: "mostly oxygen, nitrogen, and molybdenum", accumulating during the shot (Macha 2023). O, N, C, Fe, Mo were identified in remote campaigns (Catalina 2024 BP, Spanish; abstract in the GOLEM bibliography). No Zeff measurement from bremsstrahlung or spectroscopy was found for GOLEM.
- Bolometry: AXUV arrays were installed (Leitl BP 2014). Tomography of radiation was done (Leitl MT 2019; Abbasi et al. 2024 JOFE, https://doi.org/10.1007/s10894-024-00458-z). No published Prad/P_ohm fraction was found.
- Runaways: "High loop voltage and low-density" discharges favour runaway electrons (Dhyani et al. 2019 JINST 14 C09029, https://doi.org/10.1088/1748-0221/14/09/c09029). Typical runaway energies are keV, reaching ~1 MeV in dedicated runaway shots (Tunkl 2026). A student study confirmed more runaways at lower fill pressure (Pumpr SOČ 2022, abstract only). No runaway current fraction is published for GOLEM.

### 1.7 Existing GOLEM models

- A virtual GOLEM with a "real physical core" for training (Matušů BP 2014; Grover et al. 2016 FED 112 1038, https://doi.org/10.1016/j.fusengdes.2016.05.009). Contents not checked.
- Iron-core models: Markovič et al. 2013 FED (2D, https://doi.org/10.1016/j.fusengdes.2013.02.142); 2015 FED (3D ferromagnetic core, https://doi.org/10.1016/j.fusengdes.2015.03.041). These are the right references for transformer saturation and stray fields.
- No published 0D or 1D transport simulation of GOLEM discharges was found.

---

## 2. CASTOR (same vessel, 1977/1985–2006, higher Bt)

| Quantity | Value | Source |
|---|---|---|
| Machine | R = 0.4 m, a = 0.085 m, Bt < 1.5 T, Ip < 25 kA, pulse < 50 ms, 0.5 < ne < 3e19 m^-3, Te(0) < 200 eV | Van Oost et al., IAEA FEC 2006 EX/P4-34, https://www-pub.iaea.org/MTCD/Meetings/FEC2006/ex_p4-34.pdf |
| Te(0), SOL | Te in the 80–220 eV range at Bt up to 1 T, Ip ~10 kA; SOL ne ≈ (0.5–1)e17 m^-3, SOL Te ~10 eV | Schrittwieser et al., EPS 2001 P1.106, https://www.ipfn.tecnico.ulisboa.pt/cfn/EPS2001/fin/pdf/P1.106.pdf |
| Edge | Bt = 0.6–1.2 T, Ip = 6–15 kA, ne < 1.5e19; edge ne up to 2–3e18 m^-3; edge Te, Ti up to 50 eV; probes inserted 20–30 mm inside the LCFS | Stöckel et al. 2007, J. Phys. Conf. Ser. 63 012001, https://doi.org/10.1088/1742-6596/63/1/012001 |
| Overview talk | Te 0.2 keV, Ti 0.05 keV, ne ~1e19, **τE < 1 ms**, edge ne ~2e18, edge Te 10–40 eV | Stöckel, ICTP 2005, https://indico.ictp.it/event/a04318/session/41/contribution/30/material/0/0.pdf |
| LCFS vs limiter | Later configuration: limiter leading edge a = 58 mm. LCFS at the top of the torus "at ~45 mm", read as a **downward shift of 6–7 mm**; Bt = 1.3 T, Ip = 5–10 kA; the edge Te profile is assumed flat | Stöckel et al., arXiv:physics/0410208, https://arxiv.org/abs/physics/0410208 |
| Reproducibility | "Daily, about 50–70 reproducible discharges"; "~100 shots a day" | Stöckel 2007; ICTP 2005 |

No CASTOR Zeff, Prad/P_ohm or measured core Te profile was found in open sources. CASTOR had bolometer arrays and AXUV arrays (EPS 2005 P2_074, not read: bot protection). The start-up of the same machine as TM-1-MH was studied by Raicu et al. 1987 and Prinzler et al. (Czech. J. Phys.); see "PDFs needed".

Transfer to GOLEM: CASTOR ran at 2–3× higher Bt and Ip. Its Te0 (80–220 eV) and edge Te (10–50 eV) are upper bounds for GOLEM. Its geometric result, an LCFS 13 mm inside the limiter edge from a 6–7 mm shift, carries over directly.

---

## 3. Comparable small ohmic tokamaks

| Machine | R0 / a (m) | Bt (T) | Ip (kA) | ne (m^-3) | Te0 | Zeff | τE | Edge Te | Source |
|---|---|---|---|---|---|---|---|---|---|
| GOLEM | 0.40 / 0.085 | ≤0.5 | ≤8 (≤14) | 1e18–1e19 (≤3e19) | <100 eV (Spitzer) | ≈2.5 (assumed) | <50 µs | 7.5–9 eV at limiter (H) | §1 |
| CASTOR | 0.40 / 0.085 (0.058) | 0.6–1.5 | 5–25 | 0.5–3e19 | 80–220 eV | n/a | <1 ms | 10–50 eV edge, ~10 eV SOL | §2 |
| ISTTOK | 0.46 / 0.085 | 0.45–0.6 | 4–8 | 3–5e18 (ne(0) 5–10e18) | 30–120 eV; 100–180 eV in 2001 report | not measurable; 0D fit 2–3 (snippet, verify) | 0.3–0.5 ms | n/a | Malaquias 2013, https://maths.anu.edu.au/files/2013_talk_malaquias2.pdf ; IST annual report 2001, https://www.ipfn.tecnico.ulisboa.pt/cfn/Associacaoeuratom/RelatoriosDeActividades/Ano2001/CapII_Tok_final.pdf |
| NOVA-UNICAMP | 0.30 / 0.06 | 1 | ~10 | n/a | n/a | n/a | n/a | ~21 eV (LP) | https://www.scielo.br/j/bjp/a/bw9ZQGN47hj5jMSNYb7L8tj/?lang=en |
| TBR-1 | 0.30 / 0.08 (vessel 0.11) | 0.5 | n/a | n/a | n/a | n/a | n/a | n/a | Nascimento et al. 1993 JFE 12 295, https://doi.org/10.1007/BF01079673 |
| IR-T1 | 0.45 / 0.125 (limiter 0.115) | 0.6–0.9 | 30–60 | 1–4e19 | 50–200 eV | 1–2.5; ~1.5 from anomaly factor at 30 kA (snippet, verify) | 1–3 ms | n/a | arXiv:physics/0410032, https://arxiv.org/abs/physics/0410032 ; INIS https://inis.iaea.org/records/42vb9-8c944 |
| STOR-M | 0.46 / 0.12–0.125 | 0.5–1 | 20–60 | 1–3e19 | Spitzer only, not measured | n/a | 2–5 ms (USask page); ~1 ms ohmic before CT injection | n/a | https://research-groups.usask.ca/plasma-physics/research-programs.php ; IAEA FEC 1998 EXP3/02, https://www-pub.iaea.org/MTCD/Publications/PDF/csp_008c/fec1998/pdf/exp3_02.pdf |
| TCABR | 0.615 / 0.18 | 1.1 | ~100 | n/a | Thomson and ECE agree in ohmic shots | n/a | n/a | n/a | Alonso et al. 2010 RSI, https://doi.org/10.1063/1.3494379 ; https://en.wikipedia.org/wiki/Tokamak_Chauffage_Alfv%C3%A9n_Br%C3%A9silien |
| COMPASS (ohmic, circular) | 0.56 / 0.2 | ~1.15 | ~100–200 | ~1e19 | Thomson profiles | Spitzer-based Zeff from TS profiles (figure only) | from TS | probe and Thomson agree at edge | Aftanas et al. 2012 RSI 83 10E350, https://doi.org/10.1063/1.4743956 |

(COMPASS R/a/Bt/Ip are general knowledge, not taken from the cited paper; verify.) I did not find usable open data for HT-6M, KT-5, SINP, Damavand or HBT-EP in the time available. For SINP, start-up with hot-filament preionisation is in Chattopadhyay et al. 1996 Nucl. Fusion 36 1205 (not read).

Specific results that apply to the GOLEM model:
- **ISTTOK used a 0D model of the same kind** (electron, ion and atom energy balance, particle balance with τ = 0.1–0.4 ms, capacitor-bank circuit with a "perfect transformer", runaway density equation). Fitted to experiment, it gave runaways carrying **up to 20 % of Ip** at ne = 1–5e18 m^-3. Te came from Spitzer–Härm with an impurity correction, and "it was not possible to evaluate accurately the values of Zeff" (IST annual report 2000, https://www.ipfn.tecnico.ulisboa.pt/cfn/Associacaoeuratom/RelatoriosDeActividades/Ano2000/CapiiISTTOK.pdf). The EPS 2000 paper reports ⟨Te⟩ ~30–70 eV and Zeff ~2–3, best match ⟨Te⟩ = 40 eV, Zeff = 2 (snippet, verify; https://lac913.epfl.ch/epsppd3/2000/pdf/p4_035.pdf).
- ISTTOK 2001 reference discharge: q(0) ~1, q(a) ~5, β ~0.5 %, τE ~0.5 ms (annual report 2001). The paired q(0) ≈ 1 implies sawteeth or a clamped core.
- **Zeff from Spitzer depends on the Te profile**: COMPASS reports three different Zeff values from the same Thomson data. They come from integrating Spitzer resistivity over the measured Te profile, from adding neoclassical correction, and from using ⟨Te⟩ first (Aftanas 2012). The GOLEM fit faces the same Zeff–peakedness degeneracy.

---

## 4. Ramp-up physics relevant to GOLEM

1. **Skin effect and hollow profiles.** During a fast ramp, current is induced first near the surface, giving a hollow j(r) and reversed shear near the axis (general result; e.g. JIPP T-IIU Zeeman polarimetry found "an obvious skin effect" matching neoclassical conductivity, https://www.osti.gov/etdeweb/biblio/502076). DIII-D: during ramp-up the induced field drives current mainly at the edge (arXiv:2609.04546).
2. **How fast is current penetration in GOLEM? (our estimate)** Parallel Spitzer resistivity η ≈ 5.2e-5·Z·lnΛ·Te^-3/2 Ω m (Te in eV; NRL Plasma Formulary). With Z = 2.5, lnΛ = 12 and a = 0.085 m, τ_R = μ0a²/η ≈ 0.18 ms at 10 eV, 1.0 ms at 30 eV, 2.7 ms at 60 eV and 5.8 ms at 100 eV. The slowest diffusion mode decays ~5.8× faster (Bessel j0,1² ≈ 5.78). So **j(r) relaxes in ≲1 ms** in GOLEM, shorter than the 2–5 ms current rise. Strongly hollow profiles can last only for the first few tenths of a ms, unless the edge is much colder than the core. The 1D model should reproduce this. It argues against a persistent abnormal li.
3. **li bounds (standard relations, verify against Wesson, "Tokamaks").** For j ∝ (1−r²/a²)^ν: q(a)/q(0) = ν+1 and li ≈ ln(1.65+0.89ν), so li ≈ 0.5 (flat) to ~1.8 (ν = 5). Hollow ramp-up profiles give li < 0.5. Plasma inductance is L_p = μ0R0[ln(8R0/a) − 2 + li/2]. For GOLEM this gives L_p ≈ 1.07 µH at li = 1 and ≈ 2.33 µH at li = 6 (our estimate).
4. **A small column looks like high li.** If the current channel has radius b < a while the model uses a, then li_eff = li + 2·ln(a/b) (our derivation from the formula above). For b = 45–60 mm (§1.4, §2), li_eff ≈ li + 0.7…1.3, i.e. at most ~2.5–3. **This explains part of a fitted li of 5–7, not all of it.** The rest probably comes from flux the 0D circuit does not model: vessel/shell eddy current (shell τ = 15.46 ms; vessel ~10 mΩ), stray field and saturation of the iron core (Markovič 2013/2015), or the U_loop probe picking up non-plasma flux.
5. **Expanding column at start-up.** Burn-through models (DYON) make the plasma volume Vp a separate variable, distinct from the vessel volume, and use an effective connection length Lf set by stray fields. Both affect burn-through (Kim et al., arXiv:1403.0380, https://arxiv.org/abs/1403.0380). Pegasus start-up shows cross-section growth together with a fall in li (https://pegasus.ep.wisc.edu/wp-content/uploads/sites/1310/2020/01/AJR_IAEA12_paper.pdf). One start-up review states that small-bore start-up has higher li (Scribd copy, low confidence). Classic references: Papoular 1976 Nucl. Fusion 16 37 (https://doi.org/10.1088/0029-5515/16/1/004); Valovič 1987 Nucl. Fusion 27 599 (convective losses at current initiation, from the TM-1-MH group); Lloyd et al. 1991 Nucl. Fusion 31 2031.

---

## 5. Scatter, failure statistics and wall conditioning

- **No published GOLEM or CASTOR failure-rate statistics were found.** The literature only says that discharges are "reproducible" (CASTOR 50–100/day; GOLEM shot-to-shot probe series with "excellent reproducibility", Macha 2023; Nanobashvili 2025).
- Known GOLEM levers on start-up quality: fill pressure (optimum 7–11 or 7–15 mPa; collapse at low p with long delay), Bt-to-E_t delay (>2 ms makes breakdown voltage scatter "unpredictable"), U_CD, and conditioning state (Stockel 2019; Siusko 2021; Sari 2024). Stray fields set avalanche losses, and the GOLEM TF stray field is significant (Siusko 2021).
- **Where failures happen (large machine):** in the JET carbon-wall era, "more than 85 %" of non-sustained breakdowns failed in the burn-through phase, not in the avalanche (de Vries et al. 2013 Nucl. Fusion 53 053003, quoted in Kim et al., arXiv:1309.4890, https://arxiv.org/abs/1309.4890). DYON shows success turning into failure when the prefill pressure rises from 5e-5 to 7e-5 Torr at fixed loop voltage. Impurity radiation (C, O) sets the radiation barrier. Initial impurity fractions used are Be 1 %, C 0.5 %, O 0.1 % of n_D(0) (arXiv:1403.0380).
- **Conditioning and Zeff in small machines:** boronisation of T-3M and T-11M reduced radiation losses and Zeff, raised the density limit at least 3×, and lowered loop voltage to 1 V (snippet, verify; https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_25891779). On NSTX, boronisation lowered flat-top loop voltage by 20–30 % (snippet, verify; https://nstx.pppl.gov/nstxhome/DragNDrop/Scientific_Conferences/PSI/2002/papers/Kugel.pdf). GOLEM uses baking (~180 °C) plus He or H2 glow; no boronisation is reported.

---

## Recommendations for the GOLEM model

| Unknown | Prior / check | Basis |
|---|---|---|
| **Zeff** | Prior 1.5–4, centred at 2–3 (log-uniform or log-normal). Treat it as degenerate with Te peakedness and fit their combination. Do not trust Zeff values from any fit that fixes the profile shape. Allow higher Zeff in unconditioned sessions and in late-shot He. | GOLEM table 2.5 (Siusko 2021); ISTTOK 0D 2–3; IR-T1 1–2.5; COMPASS profile sensitivity; O, N, Mo accumulation (Macha 2023) |
| **Te0** | Spitzer-consistent 30–100 eV in flat-top; hard cap ~150 eV. Check against shot #29871 (Te0 ≈ 80 eV at Ip ≈ 6 kA, ne ≈ 8e18). | Svoboda 2016; Siusko 2021; Tunkl 2026; CASTOR 80–220 eV at higher Bt and Ip as upper bound |
| **Te profile shape** | Te ∝ (1−(r/a_p)²)^α + Te_edge, with α ≈ 1–3 (q(a) ≈ 3–5 and an ohmic j ∝ Te^3/2 imply ν ≈ q(a)/q(0) − 1 and α ≈ 2ν/3 if q(0) ≈ 1). Use flatter shapes if no sawteeth are seen. | standard ohmic relations (verify); ISTTOK q(0) ~1, q(a) ~5 |
| **Edge Te (at LCFS/limiter)** | 5–15 eV in H2, best guess 8 ± 3 eV; He 5–7 eV. Te_edge/Te0 ≈ 0.08–0.2. CASTOR (higher Bt) 10–50 eV is the upper bound. | Dimitrova 2024; EPS 2025 snippet (~10 eV); Schrittwieser 2001; Stöckel 2007 |
| **ne** | Line-averaged 1e18–1e19 m^-3, up to 3e19; edge ne ~1e17–3e18 m^-3 (CASTOR scale). | §1.1, §2 |
| **li** | Physical range 0.3–1.8. Values < 0.5 only in the first ~0.5 ms if a hollow profile appears. Model the extra apparent inductance explicitly: (i) a column radius below 85 mm (adds 2 ln(a/b) ≈ 0.7–1.3), (ii) vessel current with τ_shell ≈ 15 ms and R ≈ 10 mΩ (verify the value), (iii) iron-core coupling. li_eff > 3 means a circuit-model error, not physics. | §4 items 2–4; Kubincová 2021; Siusko 2021 |
| **Plasma radius / shift** | Fit a_p in 45–85 mm with prior mode ~60–70 mm, plus a horizontal shift toward the HFS of 0–15 mm. Use Mirnov-coil position where available; the camera overestimates the boundary by ~1 mm. | Nanobashvili 2025 (LCFS inside 45–80 mm at times); Macha 2023 (HFS limiter contact typical); CASTOR LCFS 45 mm vs 58 mm limiter |
| **τE** | Expect 20–100 µs (GOLEM "<50 µs"). Values approaching ISTTOK's 0.3 ms would be suspicious at GOLEM Bt and Ip. Ohmic power ~10 kW in flat-top (He). | Siusko 2021; Malaquias 2013; Macha 2023 |
| **Runaways** | At ne ≲ 3e18 and E/E_D ≳ 0.1, allow a runaway current fraction of 0–20 %. It biases Spitzer Te upward and apparent Zeff downward. | ISTTOK (up to 20 %); GOLEM E_T 1.5–3 vs E_D 5–25 V/m (Tunkl 2026) |
| **Burn-through failure (~20 %)** | Model failure as a burn-through power balance (DYON-type: P_ohm vs P_rad+ion, with Vp(t) growing). Draw stochastic initial O/C fraction (~0.1–1 % of n_H) and stray-field connection length. Check that the failure probability rises at p > ~12–15 mPa, at long Bt-to-E_t delay, and after poor conditioning. No published GOLEM rate exists, so compute the empirical rate from the shot database, binned by p, delay, U_CD and days since glow or bake. | Kim et al. 2013/2014; de Vries 2013 (85 % at burn-through); Siusko 2021; Stockel 2019 |

---

## PDFs needed

1. **Stockel J. et al. 2019**, "Operational Domain in Hydrogen Plasmas on the Golem Tokamak", J. Fusion Energy 38, 253–261, https://doi.org/10.1007/s10894-019-00215-7. Paywalled. Gives the only GOLEM comparison of unconditioned and conditioned vessels: Te, durations and operational window. Directly relevant to failure rate and Zeff.
2. **Sarancha G.A. et al. 2021**, "Hydrogen and helium discharges in the Golem tokamak", VANT Ser. Thermonuclear Fusion 44(4) 92–110, https://doi.org/10.21517/0202-3822-2021-44-4-92-110. The PDF link returned HTML. Covers start-up optimisation for H2 and He.
3. **GOLEM EPS "Tokamak GOLEM for fusion education" chapters**, esp. 2025 P4_181 and P4_184 (https://lac913.epfl.ch/epsppd3/2025/html/PDF/P4_181.pdf, …/P4_184.pdf) and 2024 P2-092. Behind bot protection, which I did not bypass. They contain the spectroscopic and Spitzer core Te (~40 eV) against probe edge Te (~10 eV) comparison.
4. **Raicu A. et al. 1987**, "The thermal ionization phase during the plasma formation in TM-1-MH tokamak", Czech. J. Phys. 37, 850; **Prinzler H., Heymann P., Stöckel J. et al.**, "Investigations of the start up phase in the TM-1-MH tokamak", Czech. J. Phys. 34, 665. Start-up physics on this exact vessel.
5. **Valovič M. 1987**, "Convective losses during current initiation in tokamaks", Nucl. Fusion 27, 599. Stray-field loss mechanism used for GOLEM breakdown.
6. **de Vries P.C. et al. 2013**, "Characterisation of plasma breakdown at JET with a carbon and ITER-like wall", Nucl. Fusion 53, 053003. Failure statistics by phase.
7. **Kim H.-T. et al. 2012**, Nucl. Fusion 52, 103016 (DYON burn-through model); **Lloyd B. et al. 1991**, Nucl. Fusion 31, 2031; **Papoular R. 1976**, Nucl. Fusion 16, 37, https://doi.org/10.1088/0029-5515/16/1/004. Burn-through and column-expansion models.
8. **ISTTOK EPS 2000 p4_035** (runaway generation, 0D-fitted Zeff 2–3), https://lac913.epfl.ch/epsppd3/2000/pdf/p4_035.pdf. Behind bot protection.
9. **Grover O. et al. 2016**, FED 112, 1038, https://doi.org/10.1016/j.fusengdes.2016.05.009, and **Svoboda V. et al. 2011**, FED 86, 1310, https://doi.org/10.1016/j.fusengdes.2011.02.069. May describe the GOLEM virtual model and the standard Te/Zeff analysis.
10. **Markovič T. et al.**, FED 2013 (https://doi.org/10.1016/j.fusengdes.2013.02.142) and FED 2015 (https://doi.org/10.1016/j.fusengdes.2015.03.041). Iron-core and stray-field model for transformer saturation and li/flux bookkeeping.
11. GOLEM theses on the wiki (not opened): Kocman MT 2015 (position control), Markovič MT 2012 (magnetic fields), Veverka BP 2014 (start-up phase), Leitl BP 2014 / MT 2019 (bolometry, tomography), Matěna MT 2015 (interferometry), Mácha MT 2020 (edge probes), Kubincová BP 2021 (shell time constant). Links are in https://golem.fjfi.cvut.cz/wiki/root/bibtex/extracts/AllWithAbstracts/docum.txt.

Note: the IOP PDFs used here (Macha 2023, Tunkl 2026, Svoboda 2016 are open access; Dimitrova 2024 is not) were served normally through the current network's subscription. No access control was bypassed.
