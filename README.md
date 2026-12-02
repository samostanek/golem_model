# GOLEM discharge model

A 0D simulator of a GOLEM tokamak discharge, calibrated on 2026 Conductor-era shots. It
takes a legacy `./Dirigent.sh --discharge ...` line (only parses it, never runs it) and
returns Ip(t), U_loop(t), Bt(t), core flux, q(a), Te, n_e, the AE Techron current, DAC A, and
the discharge length with the reason the plasma ended. It also gives the shot-to-shot
spread through Monte Carlo.

**0D only.** A 1D plasma (current diffusion and T(r) transport) was built and calibrated in rounds 4–5
(2026-11-30 → 12-02) and is now legacy: a frozen, runnable copy of the model with it is in
[`legacy/model_1d/`](legacy/model_1d/README.md). New work goes into the 0D model here.

Nothing here touches the machine. The data come from read-only HTTP GETs of
`golem.fjfi.cvut.cz/shotdir/<N>/`.

## Quick start

```bash
python -m venv venv && venv/bin/pip install numpy scipy matplotlib requests
venv/bin/python fetch_shots.py            # caches the reference shots in data/
venv/bin/python fetch_shots.py --index    # every Conductor-era shot's request and outcome -> data/conductor_index.json
venv/bin/python fetch_shots.py --stabilized   # + every shot that ran stabilization (signals, camera position)
venv/bin/python fetch_shots.py --sessions # + Session, shift and start time of every indexed shot
venv/bin/python fetch_shots.py --density  # + interferometry ne_lav of every cached shot (data/ne/, 0.1 ms means)
venv/bin/python calibrate.py              # tf circuit aux density plasma wall runaway position camera scatter
                                          # termination joint breakdown -> gm/fitted.json (density alone ~30 min)
venv/bin/python validate.py               # every cached shot from its own request -> results/validation.json
venv/bin/python test_model.py             # 19 checks, incl. the T2 regression
venv/bin/python plot_results.py validate  # results/validation.png
venv/bin/python run_proposal.py --n 60    # the proposal's shot list -> results/proposal.json
venv/bin/python plot_results.py proposal  # results/proposal_traces.png
```

To simulate one line:

```python
from gm.commandline import parse
from gm.simulate import run
from gm.montecarlo import run_many, stats
from gm.params import default_params
sc = parse("./Dirigent.sh --discharge --infrastructure.bt_ecd \"U_Bt=775,t_Bt=1000,U_cd=320,t_cd=1200\" ...")
sc.record_ms = 100
r = run(sc)                          # nominal: the reference Session's wall (#55105-#55118), no random disruption
print(r.summary)                     # duration, end reason, Ip_max, q_min, phi_end, ...
print(stats(run_many(sc, 60, default_params())))   # spread over walls, bank voltage, disruptions
```

Any parameter can be overridden: `run(sc, overrides={"amp_gain_A_per_V": -10})`.

## Web console (`api/`, `frontend/`)

A browser console on top of the model: a terminal that takes Conductor CLI lines (the legacy
`./Dirigent.sh --discharge ...` form) and session commands, with the simulated traces plotted beside it.
`api/` is a FastAPI service around the Python core; `frontend/` is React + Vite + TypeScript with Plotly.

```bash
venv/bin/pip install -r requirements.txt          # adds fastapi, uvicorn, httpx
cd frontend && npm install && npm run build && cd ..
venv/bin/uvicorn api.main:app                     # console and API on http://localhost:8000
# development: venv/bin/uvicorn api.main:app --reload  +  cd frontend && npm run dev  (http://localhost:5173, /api proxied)
venv/bin/python test_api.py                       # API checks
```

Terminal commands (`help` lists them):

| Command | Does |
|---|---|
| `./Dirigent.sh --discharge --infrastructure.bt_ecd "..." ...` | run one nominal discharge (`./Dirigent.sh`, `--discharge` optional; `\` continuations are joined). `--comment` names the run; the parts the model does not use are listed as notes |
| `session` · `session list` · `session <N>` · `session new` | show the session; list the fitted Sessions; run in Session N's fitted wall state (inventory, confinement, impurity and start-up hazard factors); or a new session (median wall, Monte Carlo adds the spread between Sessions, nothing to compare with) |
| `shots` · `compare <shot>` · `compare off` | the cached shots of the Session; overlay a measured shot (Ip, U_loop, Bt, I_ch, n_e) |
| `replay <shot>` | run a cached shot's own request in its Session, overlay what was measured, print the request as a command line |
| `mc [n] [seed]` | Monte Carlo of the last line (≤ 200 copies): 10–90 % bands of Ip, U_loop and core flux, duration histogram, end reasons |
| `set <param> <value>` · `unset <param>/all` · `params [filter]` | override model constants (`gm/params.py` names) for the session |
| `record <ms>` · `reach <x>` · `hold on/off` · `rerun` · `show` · `clear` | record length; bank reach (0.96); keep earlier runs on the plots; run the last line again; what the model read from it |

API routes (all JSON; the console sends its session config with each request, the server keeps no state):
`GET /api/health`, `GET /api/sessions`, `GET /api/sessions/{N}/shots`, `GET /api/params`, `POST /api/parse`,
`POST /api/simulate`, `POST /api/montecarlo`, `GET /api/shots/{shot}`, `POST /api/shots/{shot}/replay`.
The interactive schema is at `/docs`. From Python, `gm.commandline.parse_verbose(line)` returns the Scenario and the
notes, and `gm.commandline.to_line(scenario)` writes a Scenario back as a command line.

### Public demo (Docker, Hugging Face Space)

```bash
docker build -t golem-console . && docker run -p 7860:7860 golem-console     # http://localhost:7860
pip install huggingface_hub
HF_TOKEN=hf_... python deploy/hf_space.py <hf-user>/golem-console             # public Space; --private for a private one
```

The image holds the built console, `gm/`, `api/`, `calibrate.py` and `data/` without the raw `rtp/` and `position/`
caches (about 1 GB). `deploy/hf_space.py` uploads the committed state (HEAD) with `deploy/space_card.md` as the Space
card; the Space builds the Dockerfile and serves the console at `https://<hf-user>-golem-console.hf.space`. Run it again
to update the Space. In the image `GM_MC_MAX=100` caps the Monte Carlo copies per request and `WEB_CONCURRENCY=2` sets
the uvicorn workers; both can be overridden as Space variables.

## What is modelled

| Part | Model | Calibrated on | Quality |
|---|---|---|---|
| Toroidal field (`gm/circuit.py`) | Series RLC fired at t_Bt, crowbar diode at U_C = 0, then L/R decay | Bt of 8 shots | 2.5 mT rms. Peak ≈ 31 ms, decay τ = 43.6 ms (KB: ≈ 44 ms) |
| Current-drive circuit (`gm/circuit.py`) | Ecd bank (155 mF) → primary (N1, R1, leakage L_σ, thyristor, crowbar) → one iron core with flux φ per turn. The core couples the chamber (9.7 mΩ, 1 µH), the plasma and the 50-turn AE Techron winding. Saturation: Λ(φ) = Λ0 / (1 + (φ/φ_s)^k), φ_s and Λ0 held at the 2018 measured curve | U_loop of 10 plasma shots and 10 real_time_pid shots, with the measured Ip AND the AE Techron current imposed (2026-11-30) | 0.44 V rms per shot (mean). Vacuum shot #55009, not in the fit: 0.56 V rms |
| AE Techron + aux winding | Current source: 68 A per volt of DAC A, measured; effective coupling −8.8 turns, fitted with the core; the open-loop (Rigol) path ≈ 0.33 V per waveform unit with a 1.9 ms lag, fitted; open-circuit when unpowered | AE Techron scope of 54969–54984; U_loop of the open-loop shots | Gain from 14 shots (68–71 A/V). Its effect on the flux falls with saturation (0.42× at 0.18 V·s), which the late ramp-down of five shots confirms within 3 % |
| Breakdown (`gm/plasma.py`) | Townsend avalanche, α = A·p·exp(−B·p/E), against the connection length L_c | Plasma start time on 6 shots | ±0.3 ms. Threshold 285–300 V at 12 mPa (measured: 273 V fails, 293 V works) |
| Burn-through and flat top | 0D energy balance: ohmic power (Spitzer, scaled from the KB Te0 formula), ionization, impurity line radiation, τ_E = C_tau·0.07·a·R²·n_ref·(n/n_ref)^0.48·(q/4)^0.28 (round 3) | Ip and U_loop of 47 shots from 18 Sessions, one confinement factor per Session | Held-out Ip 0.89 kA rms median (Session known, 2026-12-02) |
| Density (round 3, `dens_model` 1) | Particle balance: electrons lost on τ_p = 1.5 ms, 80 % recycled as neutrals; ionization of the fill (20 % of the atoms); a wall inventory released at k_wall·(P_ohm/10 kW)^1.77, one inventory per Session | ne_lav of 154 shots (interferometry) | ne misfit 1.11 → 0.81 (unit 0.3e18 + 20 %). Early-November Sessions mostly 17–35e18 m⁻³ of wall gas (11–12 for 4773 and 4777), late-November 12.6–14 |
| Equilibrium and position | Required B_v vs the core's share κ·(κ_sat + (1 − κ_sat)·unsaturated fraction) plus the coil field; the column shift relaxes through the shell. The edge q uses a − shift; the resistance keeps the nominal radius (`aeff_model` 1, the column's cross-section, tested and not adopted 2026-12-02) | End times: 11 shots without position control (2.54 ms rms), #55094, #54785, #55039; vertical channel on the fast-camera z of 40 shots. No radial measurement exists (legacy Mirnov census 2026-12-02) | Crude. See limits |
| Runaway electrons (off) | A beam inside Ip (Connor–Hastie Dreicer × `re_factor`, avalanche, loss), kept by the circuit after the thermal quench | Stage `runaway` fits the post-quench tails, report only | Not adopted (`re_factor` 0): see 2026-11-30 (P2/P3) |
| Termination | Quench as the core saturates (a hazard rising with the core flux: median 0.175 V·s, width 0.0086 V·s), current decayed, radiative collapse, edge q < 2, column on the limiter, Greenwald, start-up fast quench, random MHD | End times and Ip before the end of #55105–#55118 | 2026-12-02: ends of the shots that burnt through p10–p90 43–61 ms (measured 44–62), Ip 1 ms before the end 5.0 kA (measured 4.5). The q(a) < 2 ends (59–63 ms from ≈ 7 kA) match the 3 of 11 repeats that ended late from high current |
| Shot-to-shot scatter (`gm/montecarlo.py`) | Within a Session: f_imp lognormal (σ 0.50), C_tau lognormal (σ 0.11), bank voltage ±2 %, the quench flux, a fast-quench hazard in the first 8 ms (30 /s once Ip > 1 kA), random disruptions (0.64 /s). Between Sessions: wall inventory (σ 0.38), C_tau (σ 0.19) and a factor on the start-up hazard (σ 0.53), fitted for known Sessions, drawn for a new one (`session_known=False`) | The 14 repeats #55105–#55118 (stage joint, incl. their Ip spread); per-shot factors of 154 shots (stage wall); failure counts of 226 shots in 12 Sessions (stage joint) | 2026-12-02: 15.8 % fail burn-through (measured 21 %); Ip max p10–p90 of the long copies 6.4–8.7 kA (measured 6.8–8.6) |
| FPGA PID (`gm/fpga.py`) | Bitstream behaviour: 14-bit error wrap (K2), P/I/D, output integrator (954 s⁻¹, from 1.1.0), feed-forward, K1 (fixed from 1.3.0), windows 50/75/130 ms, K19 step at the window end. Input: Ip + chamber current at 1.34 A per count, measured | The 1.3.0 RTL under Verilator (36 canned cases, `tools/rtl_1.3.0`); DAC A of the closed-loop shots 54969–54983 | DAC A within 0.52 % of full scale of the RTL in every case (`test_model.py`); within 0.06 V rms of the recorded DAC A |

All constants, with source and kind, are in `gm/params.py`. Fitted values are in `gm/fitted.json`.

## Findings from the calibration

1. **The transformer is a 33-turn primary behind a large leakage inductance, not a stiff source.** The fit gives N1 = 33.4, R1 = 0.36 Ω, L_σ = 11 mH and Λ0 = 7.2e-5 Wb/At. The saturation midpoint is φ_s = 0.125 V·s, the same as the 2018 fit's 0.126 V·s. With a plasma the loop voltage is only about a third of U_cd/N1, because the primary current needed to magnetize the core grows fast once φ exceeds ~0.1 V·s. This resolves the KB's open question on the 0.18–0.21 V·s envelope (C-70) in one direction: the curve is soft, so flux keeps coming at a falling voltage. No hard cap exists. The model was fitted only on plasma shots, yet it reproduces vacuum shot #55009 (plateau at 11 V, collapse at 15–20 ms).
2. **The AE Techron delivers 68 A per volt of DAC A, and its winding acts on the core like −10.6 effective turns.**
   - **Gain:** the scope record of 54969–54984 gives 68–71 A/V with no visible lag, so DAC A full scale (±2.2 V) commands about ±150 A. The scope clips at ±150 A; the 55 A/V of 54969–54971 is an artefact of clipping at −115 A.
   - **Coupling:** replaying those shots with the measured Ip and the measured AE Techron current imposed gives −10.6 effective turns. It halves the U_loop misfit (0.107 → 0.053 V), and all ten shots prefer −8 to −15. A positive current lowers the loop voltage: it brakes the flux swing.
   - **Open-loop waveform:** the same numbers explain #55094's open-loop waveform. Its 14 maps to 8000 counts = 2.15 V (#54984 comment), so about 147 A. Fitting the Nov-25 shots independently gives 0.168 V per unit (160 A at 14). HANDOFF 2026-11-21 says Conductor's `current_stabilization` does not power the AE Techron, but the U_loop of #55094/#55118/#54785/#55075 shows it was powered. **Check how.**
   - **Sign:** the closed-loop shots show it directly. With Ki = +1 and Ip above the setpoint, DAC A went to −2.1 V, the coil to −150 A, and that added drive. So **Kp/Ki > 0 is the destabilizing sign**, and the stabilizing loop needs Kp < 0 (with DAC A polarity as wired on 2026-11-23).
   - **Rogowski signal:** the FPGA sees Ip plus the chamber current, at 1.34 A per count (2026-11-30: replaying the measured currents through the PID model fits the recorded DAC A of 15 shots to 0.06 V rms, sd 0.012 A/count between shots; Ip alone fits 3× worse). The earlier "Ip only" finding was made with the scale fixed at an assumed 1.2 A/count.
3. **Confinement degrades with current faster than neo-Alcator.** τ_E ∝ q^2.2 (fitted) instead of q¹, at 0.10 × the neo-Alcator coefficient. The flat-top Te0 comes out at 150–200 eV, as in the KB estimate.

## Limits: read before you trust a number

- **Validity domain:** held-out validation (`validate.py`, round 3) covers 107 Conductor shots at U_cd 250–550 V, 8–15 mPa: Ip 0.97 kA rms median when the Session's wall is known, end times +3.7 ms median (late). **A Session's wall state matters as much as the request:** for an unknown Session the model's Ip is off by −2.5 kA on the long-pulse recipe. Burn-through failures: across 497 Conductor shots the model predicts 7–14 % in every bin where 12–30 % were measured, and 74 % below 300 V and 53 % below 9 mPa (stage `breakdown`): those are breakdown failures the avalanche model does not reproduce.
- **The position model is crude.** No radial measurement exists: the Conductor era records none, and the legacy limiter Mirnov coils are healthy on only 64 of 497 plasma shots, with the camera agreeing with them only in short blocks (2026-12-02, `analysis/legacy_mirnov.py`). So r(t) has no usable measurement: κ, κ_sat and c_shift reproduce the ends of 11 unstabilized shots to 2.5 ms rms, and the radial-coil gain is held at 0.2 mT/V. The vertical constants fitted on the camera z are consistent with 0. Conclusions that turn on the position waveforms (POS vs POSx) are qualitative.
- **The AE Techron's voltage compliance (300 V) and current limit (400 A since 2026-11-30) are assumed:** no model number or rating is in the KB or the Conductor tree. DAC A full scale commands only ±150 A; the open-loop shots imply ≈ 300 A if their coupling equals the DAC A path's, so 160 A cannot be the limit. In the model the flat-top lines reach the 300 V compliance at the quench. The effective coupling (−8.8 turns) is a lumped number for this one-core model, not the winding's turn count.
- **Runaway electrons are implemented but off, hysteresis and eddy currents in the shell (beyond one time constant) are not modelled.** The post-quench runaway tail (1–3 kA on the shots that run to the flux limit) is therefore absent, and so is any current the runaways carry late in a long shot. Fitted to the tails, the beam starves burn-through in this 0D model (2026-11-30, P2/P3). A per-shot remanent flux was tried and does not explain the shot-to-shot differences.
- **Shot-to-shot scatter is statistical.** The model cannot predict *which* shot fails, only how often.
- **What the request does not record.** Probe heads inside the limiter (EMTRAIC pre-flights #55137–#55176, r = 67–80 mm) and amplifiers switched off by hand ("ALL-Techrons-OFF", #55158–#55176) appear only in the discharge comment. `calibrate.as_run` handles the second; the model has no probe.

## Beyond the flux budget: pre-biasing the core (`explore_bias.py`, `build_phase6.py`)

The AE Techron's feed-forward acts from the FPGA trigger (t = 0), before the Ecd bank fires. Driving it positive (≈ 147 A at 8000 counts) pushes the core to negative flux while the primary is still open. Releasing that current at breakdown then lets the bank swing the core from about −0.09 V·s instead of 0. STOR-M normally runs its iron core with such a bias current (Mitarai et al., PLASMA 2014, 21PA-001).

| What | Model result |
|---|---|
| Vacuum, 800/400 V (B0a/B0b) | swing 0.209 → 0.293 V·s; core at −0.085 V·s when the bank fires; U_loop ≥ −4.0 V and chamber current ≥ −412 A during the bias, with Bt off (2026-12-02) |
| 775/320 V, delayed timing (t_cd 35 ms) | 2026-12-02: 50 ms without bias (flux quench), 52 ms with bias, 56 ms with bias + brake, both on q(a) < 2 (65 / 84 ms with the column held). 2026-11-29: 61 / 74.5 / 77 ms |
| Burn-through failures (40 copies) | 2026-12-02: 9/40 without bias, 6–11/40 with it: the model's start failures are now a ramp-up hazard the coil does not change. (2026-11-29: 0–1/40 with bias) |
| Lower U_cd, carried by the bias release | 775/280 V: 61 ms; 900/260 V: 69 ms, on q(a) < 2 (87 / 93 ms held). 2026-11-29: 83 / 93 ms |
| More Bt | 1100/240 V: 78 ms; 1200/220 V: 83 ms, on q(a) < 2 (100 / 103 ms held). 2026-11-29: 103 / 108 ms |
| Late negative drive (spend the saved flux when the bank fades) | worse than steady braking in every variant (70–100 ms switch times) |
| Sensitivity of the bias gain | +11 to +20 ms for coupling −8…−15 turns, wall ×0.7…×1.4, τ_E ∝ q^1.5…q^2.2 |

This needs a PID window of ≈ 130 ms (bitstream 1.3.0: dirigent branch `pid-v1.3.0`, built clean 2026-11-30, not yet on the board; `gm/commandline.py` gives a 1.3.0 line the 130 ms window and the K1 fix). It fits the existing 24-bit counter. Lines mixing PID with feed-forward also need K1 fixed. The model does not cover the core's negative branch, hysteresis or remanence, and the proposal's Phase 6.0 vacuum pair measures them first. Full numbers: `results/phase6.json`, `results/bias_sensitivity.json`.

## Results for the proposal (2026-11-29; numbers rebuilt 2026-12-02 on the joint refit, 60 Monte Carlo copies per line)

Full table: `results/proposal.md`. Traces: `results/proposal_traces.png`. Closed-loop PID check: `results/pid_validation.png`.

Two different things set the length, and the model keeps them apart:

| line (nominal run) | with the position model [ms] | position ignored: flux and q only [ms] | mean U_loop [V] |
|---|---|---|---|
| 775/320 V, POS (#55094's waveforms), no current control | 50.2 | 50.2 | 3.33 |
| 775/320 V, POS + open-loop waveform (#55094 recipe) | 53.4 | 53.4 | 3.10 |
| 775/320 V, POS + PID SPq35, Kp −1024 | 50.5 | 50.5 | 3.29 |
| 775/320 V, POS + PID SP50, Kp −1024 | 51.1 | 51.1 | 3.25 |
| 900/320 V, POS, no current control | 51.6 | 51.6 | 3.25 |
| 900/320 V, POSx + PID SPq35, Kp −1024 | 52.1 | 52.1 | 3.19 |
| 900/320 V, POSx + open-loop waveform | 54.8 | 54.8 | 3.03 |
| 1000/320 V, POSx + PID SPq35 | 53.3 | 53.3 | 3.13 |

**2026-12-02:** every line now ends on the flux quench (core ≈ 0.18 V·s) at 50–55 ms, the same with or without the
position model. The model quenches #55094's own recipe at 53.4 ms against 59.4 ms measured. Points 1, 2 and 4 below are
the 2026-11-29 reading (before the P1 quench and the refits) and no longer hold as numbers. Point 3 still holds:
Kp < 0 trims Ip (9.45 → 8.6 kA at −2048) and Kp > 0 raises it. On SP50 and SP60 the model now reaches breakdown again
after the quench (margin 1.00 at 55 ms) while the PID holds the coil current.

*As of 2026-11-29:*

1. **#55094's position waveforms cap the shot at about 60 ms.** They ramp to 0 V between 50 and 65 ms, and in the model the column then reaches the limiter. The measured records end at 62–63 ms, which fits. As long as the position waveforms end at 65 ms, neither the PID nor the 75 ms window can make a shot longer.
2. **The transformer flux sets the next limit: about 0.20 V·s.** At 775/320 V that is ≈ 66 ms at U_loop ≈ 2.8 V. Everything that lowers U_loop lengthens the shot: a lower Ip (PID flat top SP50: ≈ 71 ms) or more Bt (900 V: ≈ 71 ms; 1000 V: ≈ 76 ms, but above the 760–970 V range that has worked).
3. **The PID now has real authority.** DAC A full scale gives ±150 A, the same as #55094's open-loop waveform. Kp < 0 is the stabilizing sign: it trims Ip by 0.3–0.5 kA and raises q_min from 3.7 to 4.1. Kp > 0 does the opposite (q_min down to 2.8 at +2048). The closed-loop shots 54969–54983 already showed the wrong sign driving the coil to −150 A.
4. **Position waveforms are the open question, and the model cannot settle it.** With the POSx waveforms the 900 V lines reach the flux limit (71–72 ms), but at 775/320 V the same POSx ends the column at ≈ 55 ms in the model. Earlier calibrations gave the opposite ranking. Treat every POS-vs-POSx number as qualitative, and scan the radial waveform's late amplitude on the machine.
5. **Shot-to-shot scatter in the Monte Carlo is too narrow.** For the #55094 recipe it gives a median of 59.5 ms against 46 ms measured, because the model's end is deterministic once burn-through succeeds. 13–18 % of shots fail burn-through, as measured (21 %).

What this means for the series:
- The first change that matters is **position waveforms that last past the target length**, scaled to Ip(t).
- Next, **more Bt** (850–900 V) and a **PID flat top at or below the natural current** with Kp < 0.
- 75 ms is beyond the flux limit at 775–900 V in this model.

## A clean current: ramp, flat top, ramp down (`build_flattop.py`, `gm/trapezoid.py`)

*The table below is the first study (2026-11-30, pre-P1 model). The designs were redone on the round-3 model on 2026-12-01: see the last entry of this file.*

Bt and Ecd stay at 1.0/1.2 ms, every line runs on bitstream 1.3.0, and length is not a goal. `gm/trapezoid.py` scores Ip against a trapezoid (flat-top rms, ramp linearity, when Ip falls below 10 %) and fits the 16 `waveform_FF` breakpoints by least squares on the nominal model, with the PID in the loop. `build_flattop.py` writes `results/flattop_grid.json` (48 targets), `results/flattop_designs.json`, `results/flattop_ki.json` (12 gain sets), `results/flattop.json` and `report/flattop-data.json` for `report/golem-flat-top.html`. Open model work: `IMPROVEMENTS.md`.

| What | Model result (775/320 V) |
|---|---|
| Coil authority | ±146 A of DAC A moves Ip by about ±0.8 kA; the flat-top level must sit on the natural plateau |
| Reachable trapezoids | 7–7.5 kA, ramp to 24 ms, flat top to 46 ms, 14–16 ms ramp down. Flat tops ending at 38 ms cannot be pulled down (12–18 ms late) |
| T6 / T2 (2026-12-02, joint refit, median wall) | T6 6.6 kA 23–32 ms, robust FF + Kp −4096: flat top 0.45 % p-p nominal, 1.1 % (1.6 % worst) under shot-to-shot changes, 2.3 % doubled; Monte Carlo 85 % complete the flat top, 5/40 start failures, flat-top p-p median 1.2 %. T2 6.3 kA 22–32 ms: 0.50 / 1.25 (1.95) / 3.5 %; 82 %, 6/40, 1.7 %. Both quench at 45 ms from 3.6 kA |
| T2, 1.3.0, fitted FF + Kp −4096 (older) | Since 2026-11-30 (P1 constants): the shot quenches as the core saturates at 52 ms, in the ramp down. Ip within 5.7 % rms of the trapezoid, flat top 4.2 % rms, below 10 % at 52.1 ms; level 6.68–8.66 kA (p10–p90 of 40 copies). Before: 2.7 %, 0.9 %, 62.5 ms, 7.30–7.69 kA |
| T3, same FF, gains 0 | 9.2 % rms, quench at 49 ms; level 6.66–8.80 kA shot to shot (before: as T2, 7.09–8.10 kA) |
| T5, as T2 with Ki −1 (FF refitted) | flat top 0.69 % rms, level spread 0.20 kA, but the coil sits at 150 A for 18 ms of a median shot and the ramp down is less straight (3.2 % against 2.4 %). Without feed-forward Ki makes the loop oscillate. Ki −1 is the smallest step the register has |
| Burn-through | a −3000-count pulse at 4.6 ms (−55 A, back to 0 at 6 ms): failures 0–1/40, against 7/40 for #55094's recipe; braking there instead gives 22/60 |
| Weak spot | when the core runs out of flux. Since 2026-11-30 the model quenches there (median core flux 0.175 V·s, as the repeat set did), so a ramp down that needs flux beyond ≈ 48–52 ms is cut short. The level spread also widened (confinement varies shot to shot). Take tf/te from a reference shot (N0) on the day |

## 2026-11-30: P1 of IMPROVEMENTS.md (items 1–7)

Done by a Claude Code session; nothing touched the machine (data: the cached shots plus read-only GETs of
`shotdir/54889-54891/.../real_time_pid/acquisition.csv` for the DAC B full scale). Baseline and every step were
rerun with `test_model.py`, `calibrate.py`, `build_flattop.py --design` and `build_phase6.py`; `report/flattop-data.json`
and `report/data.json` were rebuilt, the HTML pages were not touched and nothing was republished.

### What each item did, and whether it meets its "Done when"

| item | change | before → after | done? |
|---|---|---|---|
| 1 late phase | `stage_circuit` replays with the AE Techron current imposed (scope record, or the open-loop waveform), adds the long repeats #55118/#55105/#55075 and the scope shots 54969–54984, fits `N_aux` jointly with the core, one remanent flux per shot as a nuisance (0.02 V·s prior), to `t_end − 0.7 ms`. The open-loop path got its own scale and lag (`awg_volts_per_unit` 0.154 → 0.328 V/unit, `awg_tau` 1.9 ms). φ_s and Λ0 are held at the 2018 measured curve (freed, they ran to Λ0 2.8e-3, φ_s 0.069 V·s, which barely improved the fit and drove the Phase 6 bias into saturation). `stage_plasma` gained the four long repeats and one confinement factor per shot (prior 0.3) | replay U_loop per shot: #55094 0.46 → 0.34 V, #55118 0.35 → 0.20, #55105 0.45 → 0.21; vacuum #55009 (not fitted) 0.84 → 0.56 V. Late Ip (40 ms → end), nominal: #55094/#55118/#55105 2.84/2.53/0.66 → 2.45/2.14/1.15 kA, together 2.35 → 2.07; with the per-shot factor 1.23/1.15/0.26 kA. ∫U_loop to the plasma end: model 0.176–0.189 V·s, measured 0.173–0.182 (KB 0.18–0.21) | **No** (0.7 kA together). The per-shot remanent flux comes out +0.009 to +0.014 V·s on #55094, #55105 and #55118 alike, so it does not explain #55094 vs #55105 and got no Monte Carlo distribution. What differs is the loop resistance: 0.30 vs 0.50 mΩ at 20 ms on the same recipe, and #55094 keeps 0.27 mΩ at 55 ms while the model's rises as Bt decays. A Bt exponent in τ_E and an impurity drift were tried and rejected (no gain). The likely cause is runaway electrons carrying part of the current late (all 11 long shots of 2026-11-26 show HXR throughout, KB `physics/runaway-electrons.md`), i.e. P3 item 12 |
| 2 termination | `gm/plasma.py`: each shot quenches when the core flux passes φ_q + w ln(E/ln 2), E ~ Exp(1), i.e. a hazard growing as exp(φ/w); nominal runs take φ_q. New stage `termination` fits φ_q 0.175 V·s, w 0.01 V·s to the end times and pre-quench Ip of the repeats that burnt through. The soft decay stays possible | repeat set, 240 copies: duration median 59.5 → 48.8 ms (measured 46.2); ends of the long copies p10–p90 46–62 ms (measured 44–62); Ip 1 ms before the end 1.8 → 4.3–4.7 kA (measured 4.5) | **Yes**: median within the 14-shot sampling error (a few ms), spread and pre-quench Ip match |
| 3 scatter | `gm/montecarlo.py` also varies C_tau (σ 0.31, measured by stage plasma's per-shot factors). `stage_scatter` scores the Ip(t) envelope (fraction of time each repeat spends inside the 10–90 % band), the failure rate and the duration quantiles; `Lz_peak` 1.8e-31 → 0.95e-31, `f_imp_sigma` 0.35, `hazard_base` 3 → 0.5 /s | inside the band 71 % → 88 % of the time (mean over the 14 repeats; #55106/#55114 stay at 35–53 %, the strong long shots); failures 19.6 → 20.8 ± 2.6 % (240 copies) | **Yes** in the mean (≥ 80 %, 15–25 %); not for every single shot |
| 4 AE Techron | (a) the lumped model's coupling does fall with saturation: the flux response to a coil step is 1.00/0.95/0.76/0.42 at φ = 0.05/0.12/0.15/0.18 V·s; (b) the data agree: a multiplier on the open-loop current after 50 ms (ramp down at φ ≈ 0.16–0.17 V·s) fits 1.02–1.03 on #55094, #55118, #55107, #55114, #55111. `amp_i_max` 160 → 400 A (the open-loop shots imply ≈ 300 A) | — | **Half**: coupling given as a function of φ and confirmed within 3 %. The limits still carry no source: the AE Techron model and rating are not in the KB or the Conductor tree, `/tG/www/wikiraw` is not reachable from here, and 1.3.0 shots with the stabilization scope (for `aux_late`) do not exist yet |
| 5 Rogowski | Replaying the measured Ip (+ Ich) of the closed-loop shots 54969–54983 through `Fpga` and fitting the recorded DAC A gives **1.340 A per count of Ip + Ich**, sd 0.012 between 15 shots, DAC A rms 0.057 V; Ip alone scatters 0.90–1.18 at 0.18 V. DAC B (`SignalLab_I_p`, full scale 2.07 V from #54891's flat top) against BasicDiagnostics gives 1.38–1.42: ±0.05 A/count systematic. `gm/fpga.py` `AMPS_PER_COUNT = 1.34`, `sees_chamber = True`; `gm/trapezoid.py` imports it | T2 setpoint 6250 → 5597 counts. Same T2 command and constants with the old scale: rms 6.06 vs 5.74 %, level 7.66 vs 7.68 kA | **Yes** |
| 6 FPGA vs RTL | Verilator harness `tools/rtl_1.3.0/` (the 1.3.0 RTL unchanged from `shot_window` to `dac_output`; only the Rogowski integrator and the bus are bypassed). 36 cases (step, trapezoid ramp, #55094's Ip; Kp −1024/−4096; Ki 0/−1/−2; with/without T2's FF; through saturation and the 130 ms window end), traces in `data/rtl/`, test `test_fpga_model_matches_the_1_3_0_rtl`. Fixes in `Fpga.step`: setpoint and FF taken at the middle of the step and kept to their integer part (as the RTL's PWL), the PID output integrated exactly over the step | worst case 13 % → 0.52 % of full scale (Ki ≠ 0 cases were 2–13 % off) | **Yes** |
| 7 ramp-up | `gm/plasma.py`: l_i relaxes from l_i0 at breakdown to 0.8; `gm/circuit.py` uses d(L·Ip)/dt. Fitted l_i0 5.3, τ_li 14.6 ms: an early current channel far narrower than the limiter, widening over ~15 ms (the measured U_loop stays at 5.7 V at 5 ms where the old model loaded it down to 3.2 V). New stage `density` fits `fuel_fraction` 0.14 to the interferometry of five shots (4–12 ms, rms 0.47 → 0.36e18) but is **not adopted**: burn-through radiation pins n²·f_imp, so the lower density drove f_imp to its bound and a third of the Monte Carlo copies onto q(a) < 2. `tau_fuel` was never used by the code (now said so in `gm/params.py`) | ramp-up Ip rms (start → 25 ms, 10 shots): 0.57 → 0.49 kA nominal, 0.43 with the per-shot factor (max 0.54); after 25 ms 1.50 → 1.58 nominal (item 1's constants), 0.94 with the factor; #55094 at 5/10/15/20 ms 1.0/3.1/4.8/6.1 → 0.6/3.0/4.9/6.3 kA (measured 0.4/2.6/4.9/6.7) | **No** (0.4 kA): close with the per-shot factor, not nominally; the density model needs its own evolution first |

### Report numbers that moved, and why

| number (`build_flattop.py --design`, `build_phase6.py`) | before | after | why |
|---|---|---|---|
| T2: rms / flat-top rms / below 10 % | 2.68 % / 0.88 % / 62.5 ms | 5.74 % / 4.18 % / 52.1 ms | item 2: the shot now quenches when the core flux reaches ≈ 0.175 V·s, at 52 ms, in the ramp down (before, it ended on the limiter at 60 ms). Item 1/7 raised the natural plateau (N0 7.91 → 8.73 kA), so the 7.5 kA level asks more of the coil (Ia 143 → 176 A, the 300 V compliance is reached at the quench) |
| T2 Monte Carlo level p10–p90 | 7.30–7.69 kA | 6.68–8.66 kA | item 3: confinement now varies shot to shot (σ 0.31), measured on the repeats |
| T5 / T3 rms | 2.68 / 2.88 % | 5.52 / 9.20 % | as T2 |
| R0 (#55094's recipe) | ends 59.6 ms, Ia 147 A | quench 55.1 ms, Ia 332 A | items 1 and 2: the open-loop current is ≈ 0.33 V/unit (≈ 300 A at 14), and the quench |
| Phase 6 B1ref / B1 / B2 / B3 / B4 / B5 / B6 / B7 [ms] | 61 / 75 / 77 / 83 / 93 / 103 / 108 / 98 | 45 / 60 / 64 / 75 / 87 / 98 / 104 / 87 | item 2: every line now ends in the flux quench rather than on the limiter; the bias still adds ≈ 15 ms (B1 vs B1ref), and more Bt still helps |
| Phase 6 vacuum bias B0b: core at t_cd / swing | −0.101 / 0.315 V·s | −0.085 / 0.293 V·s | item 1: refitted primary (N1 33.4 → 32.0, R1 0.36 → 0.29 Ω) and coupling (−10.6 → −8.8 turns) |
| T2 sensitivity rows | — | φ_s rows move less (6.0 / 6.6 % vs 4.9 / 8.1 %) | the quench now cuts the ramp down before a later saturation could matter |
| `gm/fitted.json` stage reports | circuit 0.039, aux 0.053 V, position 2.25 ms, scatter quantiles 10/57/59/60/60 ms | circuit 0.033 (0.44 V per shot), aux 0.048 V, position 2.24 ms (κ 0.9 → 0.8, c_shift 1.08 → 0.89), scatter 12/47/50/52/54 ms (measured 20/43/46/52/56) | items 1–3 |

What this means for the designs: the flat-top lines were tuned on a model that let the core run out softly; with the
quench that every long repeat showed, a 7.5 kA flat top to 46 ms leaves too little flux for a 16 ms ramp down. The
designs need a lower level or an earlier ramp down (`build_flattop.py --grid` was not rerun; its 48 targets still
use the old constants). The Ki comparison (`results/flattop_ki.json`) was not rerun either.

Open after P1: item 1's late-phase resistance (runaways, P3 item 12), item 4's amplifier rating, item 7's density
model. P2/P3 were not started.


## 2026-11-30: P2 and P3 of IMPROVEMENTS.md (items 8–17)

Done by a Claude Code session after P1; nothing touched the machine (data: read-only GETs of `shotdir/<N>/` for the
Conductor-era index, the stabilized shots, camera position CSVs and #53022's legacy Mirnov position). Baseline: the
post-P1 state above. After the changes: `calibrate.py` (all stages from `plasma` on), `test_model.py`,
`build_flattop.py --design --grid --ki` (grid and Ki rerun for the first time since P1), `build_phase6.py` and
`build_report_data.py`; `report/flattop-data.json` and `report/data.json` rebuilt, HTML pages not touched, nothing
republished. Items were done in the order 15, 16, 17, 11, 8/9/14, 10, 12/13; the coupled stages were iterated until
they stopped moving (position ↔ camera, scatter ↔ termination).

### What each item did, and whether it meets its "Done when"

| item | change | before → after | done? |
|---|---|---|---|
| 8 position | New stage `camera`: the fast-camera vertical centroid (`Diagnostics/FastCameras/Results/CameraVerticalPosition.csv`) of 40 shots against the model's signed z(t) (new traces `r_mm`, `z_mm`), with a free common camera offset. On #53022, which also has the legacy limiter-Mirnov position, the camera's **radial** centroid does not follow the Mirnov r (correlation −0.09; it sits 20–40 mm outboard and drifts inward on every shot, with or without coil current), the vertical one does (correlation 0.61, slope 0.5). So r(t) has no usable measurement: c_shift and g_radial stay set by end times. Stage `position` now grids κ_iron, the new `kappa_sat` (share of the iron's B_v support kept when the core saturates), c_shift and g_radial, with the done criteria as hard constraints | `br_stray_rel` 0.15 (assumed) → 0.04 ± 0.07, `g_vertical_mT` 0.05 (assumed) → −0.02 ± 0.02 (both consistent with 0); camera z offset −7.8 mm. Unstabilized end rms 2.24 → 2.49 ms; #55094 (quench off) +0.5 → +3.0 ms | **Partly**. z(t) within the 15 mm repeat scatter on 30 of 39 shots (26 with a vertical waveform), median rms 8.6 mm, but the measured z itself only spreads 16 mm, so the test is weak; r(t) cannot be tested (no usable radial measurement). Unstabilized ends ≤ 2.5 ms: yes |
| 9 higher current | #54785 and #55039 in stage position's objective. With `kappa_sat` 0 the column of #54785 (12 kA, same coil waveforms as #55094) drifts to 28–40 mm and ends on q(a) < 2 19 ms early; with the iron keeping 30 % of its support when saturated (and c_shift 0.9) it outlasts the record | #55039: −3.4 → −2.4 ms. #54785 with the quench off: −18.7 ms → outlasts its 53.9 ms end; full model: 35.2 → 46.7 ms (−7.2 ms, ends on the flux quench) | **#55039 yes; #54785 no**: its position is no longer the limit, its quench flux is (−7 ms), a P1 item 2 matter |
| 10 burn-through | New stage `breakdown` (report only): 497 usable Conductor shots from the index, each simulated with 12 Monte Carlo copies of its own request; failure = no plasma or < 5 (or < 10) ms; bins in U_CD_final and pressure; measured logistic fit | measured vs model (< 5 ms): < 300 V 0.74 ± 0.08 vs 0.14; 300–340 V 0.12 ± 0.03 vs 0.13; 340–470 V 0.12–0.21 vs 0.03–0.08; > 470 V 0.30 vs 0.08; < 9 mPa 0.53 vs 0.02; 9–11 mPa 0.21 vs 0.02 | **No**: 1 of 6 U_cd bins (the calibration regime, 300–340 V / 11–13 mPa) within its binomial error. The model has one wall state; the measured failures vary with session and are non-monotonic in U_cd. The 4.6 ms drive pulse of the flat-top lines therefore rests on the repeat set only |
| 11 confinement | τ_E = C_tau · 0.07 n20 a R² · (q/q_ref)^q_exp with q_ref = 4 (median q(a) of the calibration shots above half their peak Ip). Fitted C_tau converted exactly (0.1327 → 2.906, model unchanged), then stage plasma refitted; it reports the covariance ((JᵀJ)⁻¹s², nuisance factors marginalized) in `fitted.json` | corr(C_tau, q_exp) −0.98 (old form, same fit) → −0.75; 1σ: C_tau 3.18 ± 0.18, q_exp 2.07 ± 0.10, f_imp 0.215 ± 0.006, l_i0 5.6 ± 0.35, τ_li 17 ± 1 ms; v_drift and L_c are fully correlated (+1.00: only their combination is determined). Objective 15.86 → 15.73 (the old fit had not converged along the valley) | **Yes** |
| 12 runaways | `gm/plasma.py`: a beam I_re inside Ip (Connor–Hastie Dreicer × `re_factor`, avalanche, loss τ_re 1.5 ms; thermal resistance on Ip − I_re only); at the thermal end a beam > 200 A carries on in the circuit with loss τ_re_post 50 ms. New stage `runaway` fits `re_factor` to the tail 1–3 ms after the end of the 18 shots that run to the flux limit (≥ 55 ms; measured tails 0.6–2.9 kA, median 1.6) | `re_factor` 7.5e-3: tails rms 0.54 kA (median 1.79 vs 1.60 kA), but the beam peaks at 4.7 kA (KB: I_RE < 2 kA) and durations drop 5.4 ms; refitting plasma with it on moves q_exp 2.1 → 1.2 and τ_li 17 → 1.5 ms (late-phase Ip with per-shot factors 1.07 → 0.78 kA, nominal 1.01 → 1.17 kA), and then 26/40 repeat copies collapse in burn-through (9/40 without): scatter 4.8 → 46 | **Implemented, not adopted** (`re_factor` 0). Data constrain the beam only after the quench; generation in the ramp-up is unconstrained and in this 0D model it starves burn-through. Of ~125 shots ending from > 4 kA, 44 % keep > 0.5 kA; those are the long, low-U_loop/Ip shots, which the model cannot single out |
| 13 re-breakdown | After the plasma (and any beam) the Townsend avalanche is integrated again from the seed; summary `rebreakdown_margin` = max ln(n/n_seed)/ln(n_bd/n_seed) (≥ 1: the gas breaks down again) and its time | T2/T3/T4/N0 run to 145 ms: margin 0.31–0.54, never ≥ 1; the 130 ms window end gives ≤ 3.7 V (T2/T4: Ia 83/108 A drops to 0) | **Yes**: no re-breakdown on any line |
| 14 shell | A second, slower shell time constant was not added: the only position data the model can use (vertical camera, end times) do not ask for it; a single 10 ms shell worsened the unstabilized ends (3.8 vs 2.2 ms) | — | **Not needed by the data** |
| 15 speed | `Transformer._solve`: the 6×6 backward-Euler system solved by elimination in φ (every current is linear in the new flux), `_solve_dense` kept as the reference; plasma sub-cycle with locals and inlined Spitzer/ionization; FPGA setpoint/FF by binary search and a constant-sum shortcut when Ki = 0; AWG waveforms and Bt precomputed, traces kept in lists. `fit_feed_forward(pool=…)` computes the finite-difference columns in parallel (and no longer recomputes f(x) for the Jacobian); `build_flattop.py --design` runs the lines one after another, each on 8 workers | 11 runs (T2, T3, T5, N0, R0 and 6 Monte Carlo copies): 1.68 → 0.57 s (2.9×); traces equal to 3e-13 relative, end times identical; the closed form equals the 6×6 solve to 1e-13; pooled and serial fits give the same feed-forward. Stage plasma now takes 26 s | **Yes** |
| 16 tests | `test_model.py`: closed-form step = 6×6 solve in every switch state; `metrics` scores a synthetic trapezoid 0 (and +2 % as +2 %); `fit_trapezoid` recovers a noisy known trapezoid (I within 1 %, corners within 0.5 ms); T2 of `build_flattop.py` (command spelled out in the test) within 0.5 % rms / 0.15 kA / 1.5 ms of the stored numbers. The T2 test trips on a 10 % change of C_tau or 5 mV·s of φ_quench | 10 → 14 tests | **Yes** |
| 17 data | `fetch_shots.py --index` scans every Conductor shot (#54649–#55176, 517 with a record) into `data/conductor_index.json` (request, outcome, plasma detection, bank readbacks, stabilization flags); `--stabilized` fetches the 196 that ran current or position stabilization or `real_time_pid`; `fetch()` also keeps the fast-camera position CSVs (`data/position/`) and the legacy limiter-Mirnov `plasma_position.csv` | cached shots 48 → 205 (data/ 211 → 419 MB), 113 with camera position. No `real_time_pid` shot has run 1.3.0 yet (the 28 recorded are 1.0.0 or unrecorded), so there is no 1.3.0 stabilization capture to fetch | **Yes** (the 1.3.0 part waits for such shots; `fetch()` already takes any `real_time_pid` capture) |

### Constants that moved (`gm/fitted.json`)

C_tau 0.1327 (old form) → 3.18 (τ_E at q = 4; the old value is 2.91 in the new form), q_exp 2.23 → 2.07,
f_imp 0.178 → 0.215, l_i0 5.3 → 5.6, τ_li 14.6 → 17.3 ms, C_tau_sigma 0.31 → 0.22; κ_iron 0.8 (same),
κ_sat 0 → 0.3 (new), c_shift 0.89 → 0.90, g_radial 0.2 mT/V (held), br_stray_rel 0.15 → 0.04, g_vertical_mT
0.05 → −0.02; Lz_peak 1.0e-31 → 0.6e-31, f_imp_sigma 0.35 → 0.5, hazard_base 0.5 → 5 /s; φ_quench 0.175 →
0.185 V·s, w 0.010 → 0.007 V·s. Stages scatter and termination now use 240 copies (60 left the failure fraction and
the 10 % end quantile at the noise level), and the hazard grid was extended to 5 /s.

**What got worse.** With κ_sat 0.3 (needed for #54785) the repeat set lives longer: Monte Carlo duration median
49.8 → 53.2 ms (measured 46.2), ends of the copies that burnt through p50 59.2 ms (measured 54.3), Ip 1 ms before
the end 3.1 kA (measured 4.5), failures 20 → 17.5 % (measured 21 %). Scatter/termination scores 4.8/25 against
6.5/57 for the alternative feasible position point (g_radial 0.3, κ_sat 0), which was rejected for that reason.
Lz_peak, f_imp_sigma and hazard_base end on the edges of their grids; at 5 /s the random disruptions shorten the
long Phase 6 lines in the Monte Carlo (B6: nominal 106 ms, median 70 ms).

### Report numbers that moved, and why

| number | after P1 | after P2/P3 | why |
|---|---|---|---|
| T2: rms / flat-top rms / below 10 % / end | 5.74 % / 4.18 % / 52.1 ms / 48.2 ms | 5.27 % / 4.03 % / 57.3 ms / 53.4 ms | φ_quench 0.175 → 0.185 V·s: the quench moves from the middle of the ramp down to near its foot. The refitted feed-forward now sits on its −7200 bound from 8 to 23 ms; Ia max 176 → 159 A |
| T2 Monte Carlo level p10–p90 / median rms | 6.68–8.66 kA / 8.7 % | 6.78–8.60 kA / 10.7 % | C_tau_sigma 0.31 → 0.22 narrows the level; the 5 /s disruption hazard ends more copies early |
| T3 / T4 / T5 rms | 9.20 / 5.24 / 5.52 % | 8.56 / 5.08 / 4.81 % | as T2 |
| R0 (#55094's recipe) end / rms | 51.3 ms / 6.33 % | 56.6 ms / 5.07 % | as T2 (measured #55094: 59.4 ms) |
| Phase 6 B1ref / B1 … B7, nominal [ms] | 45 / 60 / 64 / 75 / 87 / 98 / 104 / 87 | 51 / 65 / 71 / 81 / 91 / 100 / 106 / 93 | the later quench; the bias still adds ≈ 15 ms |
| Phase 6 Monte Carlo medians [ms] | 42 / 59 / 64 / 75 / 88 / 98 / 104 / 86 | 48 / 63 / 68 / 78 / 84 / 93 / 70 / 86 | the random-disruption rate (5 /s) on 100 ms lines |
| flat-top grid best (flux only) | (not rerun since before P1) | 8.0 kA, 3.6/24/46/60 ms at 2.1 % rms; 7.5 kA, 20/46/60 at 2.8 % | rerun with the current constants (`results/flattop_grid.json`) |
| Ki comparison (`results/flattop_ki.json`) | (not rerun since before P1) | T2 flat rms 4.03 % nominal / 10.8 % Monte Carlo median; Ki −1 (T5) 4.35 / 7.4 % | rerun; Ki −1 now narrows the shot-to-shot flat-top error |
| T2 sensitivity rows | — | confinement −20 %: rms 9.9 %; wall ×0.7: 6.7 %; φ_s 0.145: 7.6 %; others ≤ 6.3 % | — |

Open after P2/P3: the radial position has no usable measurement (the camera centroid is not the column's position);
runaways need a constraint on the ramp-up beam before they can be switched on; burn-through failures outside the
calibration regime (session-dependent wall state, low U_cd, low pressure); the repeat-set durations ~4–7 ms long since
κ_sat; the AE Techron rating (item 4); no 1.3.0 `real_time_pid` shot exists yet to check the FPGA model in a discharge.

## 2026-11-30 (round 3): held-out validation, Session wall state and density, joint fit

Done by a Claude Code session after P2/P3, on the four next steps proposed there. Nothing touched the machine (data:
read-only GETs of `shotdir/<N>/conductor/discharge.json` and `Diagnostics/Interferometry/Results/ne_lav.csv`). The
order was 1 (validation), then 4 and 3 (density, Session wall), then 2 (joint fit), because the validation showed the
coupled stages would otherwise be fitted on top of a wrong density. After the changes: `calibrate.py density plasma
wall joint breakdown`, `test_model.py`, `build_flattop.py --design --grid --ki`, `build_phase6.py` and
`build_report_data.py`. `report/flattop-data.json` and `report/data.json` were rebuilt, the HTML pages were not touched
and nothing was republished. Copies of `gm/fitted.json` and `results/*.json` from before this round are in
`results/history/` (`fitted_before_round3.json`, `results_before_r3/`).

### 1. Held-out validation (`validate.py`, new)

Every cached Conductor shot (181 usable, 205 cached) is simulated from its own request and scored against its record:
Ip and U_loop misfit from the start to 1 ms before the measured end, start and end times, and with 24 Monte Carlo
copies the failure fraction and where the measured end falls in the copies' end times (PIT: 0.5 on average for a
calibrated scatter). Shots that any constant-writing stage fits on are flagged "calibration"; 107 are held out.
Results: `results/validation.json` (Session known), `results/validation_session_unknown.json`,
`results/validation_before_round3.json`.

What it found first, before any change:

- **The model ran long and high.** Held out: end +7.0 ms (median), PIT mean 0.21, Ip +1.0 kA (median bias), 1.8 kA
  rms; at U_cd 430–470 V Ip was +2.1 kA (Session 4774: 18 kA modelled, 10.5 kA measured).
- **The request is not always what ran.** #55158–#55176 say "ALL-Techrons-OFF" in their comment while the request has
  both stabilizations on: as requested the model gives 55 ms, as run (stabilization off) 30.7 ms; measured 27–28.5 ms.
  `calibrate.as_run` now applies this. The EMTRAIC pre-flights #55137–#55176 had a probe head at r = 67–80 mm, inside
  the limiter; validation scores them as a separate group.
- **The confinement each shot needs is a Session property, and mostly density.** One C_tau factor fitted per shot
  (stage `wall`, 154 shots) spread 0.66 (log) between Sessions and 0.24 within; Sessions before 4809 needed −0.5 to
  −1.5. Raising f_imp ×3 moves U_loop by < 0.2 V at 200 eV, so impurities are not the knob. Regressed on the measured
  ne_lav and q, the factors give R² 0.85 (residual 0.24, the within-Session spread): the early-November Sessions ran
  at 3–7e18 m⁻³, the late-November ones at 1–1.3e18, at similar fill pressure. The model's density came only from the
  fill.

### 4. Density (stage `density`, `gm/plasma.py` `dens_model` 1)

`fetch_shots.py --sessions` adds `session_number`, `shift_number` and `started_at` to the index (517 shots, 42
Sessions); `--density` caches ne_lav of 142 shots as 0.1 ms means (3.8 MB). Measured ne_lav: ~1.2e18 2 ms after the
start, a dip to 0.3–1e18 at 4–10 ms, then a rise with Ip that is Session-dependent (to 5–12e18 early in November,
1.3–1.7e18 after the late bake + glow), sometimes falling again while Ip is flat (#54785): a finite wall reservoir.

The particle balance (`gm/params.py`, constants with source): electrons ionize from the fill's ionizable share and are
lost on τ_p, a share R comes back as neutrals, and a wall inventory Q is released at k_wall·(P_ohm/10 kW)^k_wall_exp.
The update is exactly conservative (new test). Fitted to the 154 shots with one Q per Session: fuel_fraction 0.203 ±
0.005, τ_p 1.5 ± 0.4 ms, R 0.80 ± 0.04, k_wall 5.5 ± 0.2 /s, exponent 1.77 ± 0.03; ne misfit 1.11 (old model) →
0.81. Q per Session: 12.6–14.0e18 for 4809–4814 (after the bake), mostly 17–35e18 for the early-November Sessions (11–12 for 4773 and 4777, 55 for 4790 from one shot),
21.8e18 for 4815 (the probe Session). The dip at 4–10 ms is only partly reproduced.

Confinement now depends on the model's density: τ_E ∝ (n/1.2e18)^n_exp. Stage plasma, refitted on 47 shots (the 10
calibration shots plus up to 3 from every Session) with one confinement factor per Session: C_tau 4.81 ± 0.23,
**n_exp 0.48 ± 0.02, q_exp 0.28 ± 0.05** (was 2.07: the measured density took over what q stood in for),
f_imp 0.152, l_i0 6.0, τ_li 29 ms. Session factors −0.38 to +0.39.

### 3. Session wall state (stage `wall`, `calibrate.shot_params`)

With the density model, the per-shot C_tau factors of 154 shots spread 0.34 (sd, was 0.63) around 0 (was −0.46), none
at the bound (7 before); split robustly, **0.20 between Sessions (was 0.66) and 0.12 within (was 0.24)**. Consecutive
Sessions now correlate 0.43 (was 0.19). Predicting each shot from the other shots of its Session (leave-one-out)
lowers its misfit on 71 % of shots. The Session factor does not explain failure rates (correlation −0.29 over 15
Sessions).

How a Session enters the model: `calibrate.shot_params(P, shot)` applies its wall inventory (stage density) and
confinement factor (stage plasma); `run_many(..., session_known=False)` draws both from the spread between Sessions
for a Session nobody has measured yet. `default_params()` applies the **reference Session** (report
`reference_session`: 4812, the repeat set's Session, on which stage joint fits the scatter), so the report lines
describe the post-bake long-pulse machine; `default_params(wall="median")` gives the median over Sessions.
`C_tau_sigma` is now the within-Session spread and `C_tau_sigma_session` the new between-Session one.

### 2. Joint fit (stage `joint`)

κ_sat, c_shift, Lz_peak, f_imp_sigma, hazard_base, φ_quench and its width together, on the position ends (soft
version of stage position's criteria), and on ONE 240-copy Monte Carlo of the repeat recipe in 8 chunks with fixed
seeds (common random numbers) for the scatter and termination scores. Nelder–Mead collapsed onto its start (J jumps
±3 between neighbouring points when a copy flips between failing and not), so it is a coordinate pattern search: 91
evaluations, 3 minutes. J 74.9 → 12.4:

| | before | after | measured |
|---|---|---|---|
| unstabilized ends rms | 2.60 ms | 2.57 ms | — |
| #55094 / #54785 / #55039 end, quench off | +0.6 / outlasts / −3.5 ms | −1.6 / outlasts / −3.9 ms | — |
| repeat durations, quantiles 0.2–0.8 | 45 / 51 / 53 / 54 / 57 ms | 21 / 43 / 50 / 52 / 54 ms | 20 / 43 / 46 / 52 / 56 ms |
| burn-through failures (< 10 ms) | 1 % | 18 % | 21 % |
| repeats inside the model's 10–90 % Ip band | 85 % | 98 % | — |
| ends of the copies that burnt through, 0.1–0.9 | 34 / 52 / 57 / 60 / 63 ms | 41 / 49 / 56 / 57 / 61 ms | 44 / 50 / 54 / 60 / 62 ms |
| Ip 1 ms before the end | 4.5 kA | 5.2 kA | 4.5 kA |

("before" is the P2/P3 constants on the new density model.) New values: κ_sat 0.4, c_shift 1.0, Lz_peak 1.3e-31,
f_imp_sigma 1.23, hazard_base 3.2 /s, φ_quench 0.181 V·s, width 0.0104 V·s; none at a bound. **f_imp_sigma 1.23 is
large** (a factor 3.4 per sd in the impurity content): it is what lets the repeat set fail 18 % of the time, and it
over-predicts failures elsewhere (next section).

### Validation after the round

| held out (107 shots) | before | after, Session known | after, Session unknown |
|---|---|---|---|
| Ip rms, median | 1.81 kA | **0.97 kA** | 1.67 kA |
| Ip bias, median | +1.01 kA | −0.03 kA | +0.31 kA (−2.5 kA at 300–340 V) |
| U_loop rms, median | 1.98 V | 2.12 V | 2.05 V |
| end, model − measured, median | +7.0 ms | +3.7 ms | +3.0 ms |
| PIT mean / KS distance | 0.21 / 0.52 | 0.34 / 0.33 | 0.35 / 0.31 |
| failures < 5 ms, model (measured 4.7 %) | 5.8 % | 12.5 % | 12.1 % |

Stage `breakdown` (497 indexed shots): 2 of 6 U_cd bins within error (was 1); the model now predicts 7–14 % failures
in every bin, against 74 % measured below 300 V, 53 % below 9 mPa and 12–30 % elsewhere. Within the cached
(mostly stabilized) shots it predicts too many (12 % against 5 %). Item 10 stays open: the remaining failures are
breakdowns at low U_cd and pressure, which the avalanche constants (v_drift, L_c) do not reproduce.

### Report numbers that moved, and why

| number | after P2/P3 | after round 3 | why |
|---|---|---|---|
| T2: rms / flat-top rms / flat level / below 10 % | 5.27 % / 4.03 % / 7.68 kA / 57.3 ms | 9.6 % / 6.7 % / 7.95 kA / 56.5 ms | the reference Session confines better (C_tau ×1.25 over the median): the plasma takes more current and the feed-forward sits on its ±7200 bounds 25 ms (DAC saturated). The T2 test was updated |
| T3 / T4 / T5 nominal rms | 8.56 / 5.08 / 4.81 % | 12.4 / 11.7 / 7.8 % | as T2 |
| T2 Monte Carlo: start failures / median rms | — / 10.7 % | 9 of 40 / 15.3 % | f_imp_sigma 1.23 |
| flat-top grid best | 8.0 kA, 24/46/60 ms at 2.1 % | 8.0 kA, 24/46/60 ms at 4.4 % | as T2 |
| Phase 6 B1ref / B1 … B7, nominal [ms] | 51 / 65 / 71 / 81 / 91 / 100 / 106 / 93 | 50 / 62 / 79 / 68 / 74 / 99 / 97 / 89 | the biased lines now carry ~10 kA and B1–B4 end on q(a) < 2 |
| Phase 6 Monte Carlo medians [ms] | 48 / 63 / 68 / 78 / 84 / 93 / 70 / 86 | 45 / 53 / 54 / 62 / 66 / 76 / 80 / 63 | as above, plus the wider f_imp spread |

Tests: 17 (new: the particle balance conserves electrons + neutrals + wall gas and loses particles with R < 1).

### Open after round 3

- **Breakdown at low U_cd and pressure** (74 % / 53 % measured failures, 7 % modelled): the avalanche model.
- **f_imp_sigma 1.23 rests on one Session's failures**; with the Session known, the other Sessions fail less than the
  model says. A failure term over all Sessions in stage joint (from the index, as stage breakdown) would constrain it.
- **End times still +3.7 ms late** on held-out shots (PIT 0.34). The flux quench is fitted on one Session.
- **The density dip at 4–10 ms** and the onset of the wall release are only roughly reproduced (a 0D reservoir
  driven by P_ohm²); runaways (item 12) can now be revisited, since the ramp-up density is closer to the measurement.
- **A new Session's wall is not known in advance:** the between-Session spread (C_tau 0.20, inventory 0.34) is what a
  proposal for a future Session must carry. The first shots of a Session (their Ip, U_loop and ne_lav) fix it.

### Round 3b: an impurity factor per Session (stage joint's failure term)

The round-3 constants made every Session fail 7–17 % of the time in the model, where the measured Sessions range from
0 % (4813, 4815) to 31–43 % (4807, 4808), and the rates follow neither the Session's wall inventory nor its
confinement factor. Stage joint now has a third data set: every indexed shot (262 in 13 Sessions with a known wall,
reached U_cd ≥ 285 V, ≥ 9 mPa; the reference Session 4812 is left to the repeat-set terms) simulated from its own
request with 8 copies on a grid of f_imp factors e^w. Each Session gets the w that maximizes its Bernoulli likelihood
under a normal prior whose width is set by empirical Bayes; the term is the deviance. `shot_params` applies the
factor; `run_many(session_known=False)` draws it with `f_imp_sigma_session`.

Result: the pattern search found no better point for the seven joint constants (lowering f_imp_sigma worsens both the
repeat set and the Session term), so they stay as in round 3; the new numbers are the Session factors (ln f_imp from
−0.5 for 4815 to +1.15 for 4808; spread 0.54). Session failures, measured / model: 4773 0.33 / 0.34, 4774 0.26 /
0.30, 4803 0.28 / 0.29, 4807 0.31 / 0.21, 4808 0.44 / 0.41, the clean Sessions 0–0.10 / 0.08–0.15. Stage breakdown
(497 shots, < 5 ms): 3 of 6 U_cd bins and 2 of 4 pressure bins within error (round 3: 2 and 1); below 300 V 0.74
measured against 0.18. Held out (cached shots, Session known): Ip rms 1.11 kA (round 3: 0.97; the factors change
Z_eff under constants fitted without them), end +4.1 ms, failures 14 % against 4.7 % measured among the cached shots
(which are mostly stabilized shots: the failures of a Session fall on its other requests).

**Not adopted: refitting stage plasma with the factors applied.** It moves f_imp 0.152 → 0.036 (stage plasma
constrains f_imp only through Z_eff), after which the failures collapse to 3–5 % in every bin and T2 rises to 13.6 %
rms. f_imp is set by two data sets that disagree in this model (I_p/U_loop and failure counts); the stage-plasma
constants therefore stay those of round 3, fitted without Session impurity factors. Report data: the reference
Session's factor is 1 by definition, so the round-3 report numbers stand (rebuilt to check).

## 2026-11-30 → 12-02 (rounds 4–5): the 1D plasma, now legacy

**Since 2026-12-02 the model is 0D only.** The 1D plasma (`legacy/model_1d/gm/plasma1d.py`, current diffusion and T(r)
transport, `plasma_model` 1 with the overlay `gm/fitted_1d.json`) did not beat 0D on held-out shots and its refit loop did not
converge. It is kept, runnable, as a frozen copy of the whole model in [`legacy/model_1d/`](legacy/model_1d/README.md),
together with its stages (`plasma1d`, `wallgas`, `session1d`), scripts, results and the full write-up of rounds 4, 4b–4d,
5, steps 2b/1 and the stopped refit loop. Code comments that cite "README round 4/4c/4d/5" point there.

What those rounds left in the 0D model:
- **GOLEM's U_loop is d(φ)/dt** of the core: at the fastest Ip falls of the 20 circuit shots the measured 2–46 V equals the
  replay's d(φ)/dt within 0.1–4 V, where a pickup correction would subtract 5–31 V. So `loop_pickup` stays 0 and stage
  circuit was not refitted (`calibrate.CIRCUIT_PICKUP = 0`). The 20–45 V spike at the end of failed shots is inductive.
- **The 26 cached short shots** fall into density-limit collapses (9; all shots 1–3 of their Session), fast quenches in
  the ramp-up (15; mechanism not identified) and weak drive (2) (`docs/research/design-takeaways.md` §0b). The 0D answer
  to the fast quenches is `hazard_startup` (2026-12-01/02, below).
- **0D options added for the 1D overlay, off in the fitted 0D model:** `coupling_consistent`, `loop_pickup`,
  `E_ion_model`, `en_model` (electron-neutral start-up resistance), `imp_model` (wall-gas impurities, `wall_yield`
  kept at 0: an outflux source stalls start-up), `lz_model` (ADAS non-coronal C/O table, `gm/radiation.py`), and the
  first-shot wall-gas factor (`inv_first`, `inv_kc`; 1 in 0D). They work in `Plasma0D` and have tests.
- **Held-out comparison at the freeze** (102 shots, final 0D constants, paired per shot): the best 1D (step 1) is even
  with 0D in U_loop (57/45, p 0.79) and slightly behind in Ip (41/60, p 0.004).

## 2026-12-01: review of rounds P1–5, and the flat-top redesign on the round-3 model

Done by the session that wrote `IMPROVEMENTS.md`; nothing touched the machine. 0D model, `gm/fitted.json` unchanged.

**Independent checks of the rounds.**
- `test_model.py`: 25 pass (1.5 s).
- `validate.py --mc 8` reproduces the stored held-out numbers: Ip 1.11 kA rms (median), bias +0.03 kA, ends +4.1 ms, model
  failures 12 % against 4.7 % measured.
- Repeat set, 200 copies: duration quantiles 43/50/52/55 ms against 44/46/52/56 measured; long-shot median 51.9 against
  52.6 ms. The first model gave 57/60/60/60.
- #55094/#55118 (in-sample) are within about 0.5 kA to 45 ms, then quench 4 ms early.
- Speed: 0.05 s per shot.

**Found in the review.**
- **The within-Session Monte Carlo spread is about twice the measured one.** Repeat recipe, 166 long copies: Ip max
  p10–p90 4.1–10.0 kA against 6.8–8.6 kA for the 10 measured long repeats; Ip at 20 ms 2.2–7.3 against 5.9–7.1 kA.
  24 % of copies end on q(a) < 2, which no repeat did. Lowering `f_imp_sigma` (1.23 → 0.35) narrows the spread a little
  but keeps 17 % q(a) < 2 ends and drops failures to 1 % (measured 21 %). The q(a) < 2 ends come from the column's shift
  shrinking a_eff, i.e. the position model. The "98 % of the time inside the 10–90 % band" of round 3 is met because
  the band is wide.
- **`gm/trapezoid.setpoint_string` ignored the chamber current** after round P1 set `sees_chamber = True`. The PID then
  saw 0.5–0.8 kA above a zero setpoint from the bank's trigger on and braked before breakdown (T2: 14/40 burn-through
  failures against 5/40 for feed-forward alone), and held Ip about 0.4 kA low. `setpoint_string(tgt, tail, ich)` now
  adds the chamber current of a reference run (14 breakpoints from 1.2 ms); `build_flattop.chamber_current(wall)`
  takes it from N0 on the line's wall.
- **The burn-through pulse** at 4.6 ms now lowers failures only from about 13 % to 9 % (120 copies, both walls);
  braking there gives 15 %.
- A stray `gurobi.log` (licence details) sits in this folder.

**Flat-top redesign** (`build_flattop.py`, `report/golem-flat-top.html` version 3):
- **Per-line wall.** `WALLS` holds `default_params(wall="median"|"reference")`. T2–T5 are designed for a median wall,
  T2r for Session 4812's.
- **The day's wall.** N0 plateaus at 7.2 kA (median) against 9.5 kA (4812; there it ends on q(a) < 2 at 46 ms).
- **Grid** (36 targets per wall, `GRID`). Best: median 7.0 kA, 22/36/50 ms, 2.2 %; 4812 9.0 kA, 26/44/58 ms, 4.1 %.
  Every target ends in the flux quench with 2–4 kA left.
- **T2** (median, FF + Kp −4096): rms 2.6 %, flat top 0.78 %, ramp 0.35 %, ramp down −0.59 kA/ms, quench at 45.1 ms
  from 2.5 kA. **T2r**: 8.2 % (flat 0.73 %, q min 3.0), quench at 55.9 ms from 4.1 kA.
- **Ki** (`results/flattop_ki.json`): Ki −1 flattens the nominal flat top (0.65 % against 0.78 %) at the coil's
  limit; the Monte Carlo cannot rank the variants (spread above). Ki stays 0.
- **×2 gain** before the AE Techron (`results/flattop_auth2.json`): median wall, flat top to 34 ms, quench from 1.0 kA
  instead of 2.7 kA; 4812's wall 3.1 kA instead of 4.1.
- **Sensitivity:** T2 on 4812's wall 39 % rms, confinement ±20 % moves its level −0.9/+0.5 kA; coupling, coil gain,
  quench flux ±5 mV·s and bank −2 % move it under 0.4 points.
- **Re-breakdown margin** after the quench: 0.40–0.59 on every line.


**What-ifs** (`build_flattop.py --whatif` → `results/flattop_whatif.json`; `PidConfig.ki_scale` and the `pid_extra`
argument of `gm/trapezoid.simulate`/`fit_feed_forward` are model-only knobs, not command-line parameters):
- **A finer Ki step** (Ki × 2^-k, Kp −4096, median wall, feed-forward refitted each time). Nominal flat top 0.78 → 0.75
  → 0.72 → 0.65 % rms for Ki_eff 0, −1/16, −1/4, −1. With confinement +20 %, its rms falls 6.8 → 5.8 → 3.7 → 2.8 %;
  with −20 %, no Ki helps (15–16 %). Worth having to set Ki between 0 and −1, but not the main limit.
- **A second AE Techron** (twice the A/V into the same winding, 300 A at full scale, each amplifier keeping 300 V).
  T2's trapezoid: flat top 0.46 % (0.78), ramp down 0.72 % (1.32). With the flat top to 34 ms and the ramp down to
  46 ms, Ip is at 0.85 kA at the quench (2.5 kA today). Errors under plasma changes are about 1.5× smaller. Session
  4812: 4.9 % against 8.2 %, quench from 2.9 kA. The amplifier's pulse rating and the winding are unchecked.

**Straightness first (user, 2026-12-01).** The flat top's straightness now leads the design.
- **Fit:** the flat top weighs `W_FLAT` 25× the ramps.
- **New metrics** (`gm/trapezoid.metrics`): `flat_dev_pct` is the rms about the flat top's own mean, and
  `flat_tilt_pct` its drift.
- **Scoring:** every line and what-if is scored by `build_flattop.straightness()`. It reports the flat top's
  peak-to-peak under shot-to-shot-sized changes (confinement ±10 %, impurities ×0.8/×1.25) and doubled ones (±20 %,
  ×0.7/×1.4), with position held.
- **The grid** now ranks targets on that, with Kp −4096 in the loop.

What it found:
- **Level and timing.** The coil can hold a flat top straight only by braking, so the level sits about 13 % below
  the plateau (6.3 kA on a median wall, 8.5 kA on Session 4812's). The flat top ends 4 ms before the plateau
  starts to fall: at 6.3 kA the mean peak-to-peak is 1.2/2.0/3.4/4.4 % for flat tops ending at 30/32/34/36 ms.
- **Burn-through.** The 8 ms feed-forward breakpoint is pinned at 0. A brake there failed burn-through with a −15
  turn coupling.
- **T2** (6.3 kA, 22–32 ms, FF + Kp −4096): 0.56 % nominal, 1.8 % mean (2.5 % worst) under shot-to-shot changes,
  5.0 % under doubled ones.
- **Ki.** At 150 A, Ki −1 gives 8.0 %; a finer Ki (−1/64, −1/16) changes nothing and −1/4 gives 4.1 %.
- **Second AE Techron with Ki −1:** 0.8 % mean (1.1 % worst), 1.8 % under doubled changes. On Session 4812's wall
  Kp alone is better under doubled changes (2.9 % against 5.9 %).

**Is there more in the coil? (user, 2026-12-01).** T2's nominal run reaches +150 A only in the ramp down (35 ms), so
the coil looked under-used. `build_flattop.py --range` (cached in `results/flattop_range.json`) checks what that
margin is for, and then spends it on purpose.
- **Where the margin goes** (`coil_use()`, T2 under the straightness changes, position held):
  - **Stronger plasmas need more brake.** With confinement +10 % or impurities ×0.8 the coil reaches +150 A at
    32–33 ms, as the flat top ends; doubled changes reach it at 29–31 ms.
  - **Weaker plasmas need more drive.** With impurities ×1.25 or ×1.4 the coil sits at −150 A in the ramp up from
    14–16 ms.
  - **The feed-forward cannot move the margin far.** 100 A of coil holds Ip about 0.7–0.9 kA from N0, so the coil
    current follows from target − N0. The feed-forward only shapes the path.
- **Robust fit:** `gm/trapezoid.fit_feed_forward(..., robust=[overrides])` also fits the flat tops of changed
  plasmas, each on its own straightness (Ip about its own flat-top mean). `RANGE_TRAIN` is confinement −8 % with
  impurities ×1.15, +8 % with ×0.87, −7 %, and impurities ×0.85, kept apart from the scoring sets. With
  `robust=None` the fit is unchanged.
- **Found** (mean bend under shot-to-shot changes, worst in brackets, doubled changes after the slash):
  - **On T2's target** (T2: 1.8 % (2.5 %) / 5.0 %): robust 1.8 % (2.0 %) / 4.8 %; robust with the feed-forward up
    to full scale 1.9 % (2.2 %) / 4.8 %; robust with Kp −8191 2.4 % (4.1 %) / 6.6 %.
  - **Wider costs:** at 6.3 kA, flat tops ending at 34 and 36 ms give 3.0 % and 4.6 %; a ramp ending at 20 ms gives
    2.4 %.
  - **Higher works with a later ramp end:** 6.6 kA from 23 to 32 ms gives 1.8 % (2.1 %) / 3.8 %; 7.0 kA from 24 to
    32 ms gives 1.9 % (2.5 %) / 3.9 %. At 6.3 kA the 23 ms ramp end alone gives 1.8 % (2.0 %) but 4.9 % doubled.
- **T6** (`DESIGNS["T6"]`, `ROBUST`; now recommended, T2 its 6.3 kA fallback): 6.6 kA, 23–32 ms, robust
  feed-forward + Kp −4096.
  - Nominal 0.60 %; 1.8 % (2.1 %) under shot-to-shot changes; 3.8 % under doubled ones.
  - Monte Carlo: 5/40 burn-through failures, 80 % completed the flat top (T2: 4/40, 85 %).
  - On the other wall it bends 10.6 % (T2: 15.7 %).
  - Its coil is at +62 A at 32 ms (T2: +101 A), so a stronger plasma reaches +150 A only after the flat top
    (34–35 ms; doubled changes 32–34 ms).
- `build_flattop.py` now fits only the designs missing from `results/flattop_designs.json`, unless given `--design`.

## 2026-12-01/02: 0D joint refit and the within-Session spread (Agent A)

0D only (`gm/fitted.json`); the 1D overlay inherits it. Backups and logs are in `results/history/`:
`fitted_0d_before_joint_2026-12-01.json` (original), `fitted_0d_after_density_wall_camera_noprobe.json`,
`fitted_0d_after_joint3b.json`, `fitted_0d_before_joint_spread.json`, `fitted_0d_after_joint_spread_run1/2.json`,
`fitted_0d_after_joint_spread.json` (final); `joint3b_0d_rerun_2026-12-01.log`, `joint_spread_0d*_2026-12-02.log`;
checks in `checks_task1_joint3b/` and `checks_task2_joint_spread/` (test_model, `validate.py --mc 24`, breakdown,
`build_flattop.py --design`, `build_phase6.py`, `build_report_data.py`; report JSON rebuilt, HTML not).

### 1. Probe shots out of stages density, wall and camera (IMPROVEMENTS item 18)

- density: `fuel_fraction` 0.203 → 0.183, `tau_p` 1.55 → 1.33 ms, `recycling` 0.80 → 0.82, `k_wall` 5.50 → 7.30,
  `k_wall_exp` 1.77 → 1.50. Session 4815 keeps 2 density shots (inventory 21.8 → 44.3e18, poorly constrained),
  4814 keeps 4.
- wall: `C_tau_sigma` 0.124 → 0.113, `C_tau_sigma_session` 0.202 → 0.187.
- camera (its 40 shots changed): `br_stray_rel` 0.041 → 0.108, `g_vertical_mT` −0.019 → 0.007.
- Held-out (`validation_0d_baseline_noprobe.json`): Ip rms 1.107 → 1.106 kA, U_loop 2.01 → 1.85 V, end +4.1 → +3.7 ms,
  model failures 14.1 → 10.3 % (measured 4.7 %).

### 2. joint3b: the round-3b objective rerun after the cache-key fix

Stage `joint3b` (Session factors on f_imp, no spread term) moved `kappa_sat` 0.4 → 0.5, `phi_quench` 0.181 → 0.185,
`phi_quench_w` 0.0104 → 0.007, `f_imp_sigma_session` 0.54 → 0.73. `Lz_peak`, `f_imp_sigma` 1.23, `hazard_base` 3.23 and
`c_shift` 1.0 stayed. Checks (`checks_task1_joint3b/`), against the original constants:

| | original | joint3b |
|---|---|---|
| held-out Ip rms / U_loop rms (median) | 1.107 kA / 2.01 V | 1.181 / 2.09 |
| held-out end time (median, abs) | +4.1 / 4.9 ms | +5.7 / 5.9 |
| model failures (measured 4.7 %) | 14.1 % | 10.0 % |
| T2 nominal rms / flat-top p-p | 18.2 / 0.56 % | 18.6 / 0.54 |
| T2 Monte Carlo flat-top p-p median / p90 (40 copies) | 10.4 / 21.2 % | 11.4 / 19.4 |
| phase 6 B2 / B5 / B7 nominal duration | 79 / 99 / 89 ms | 59 / 84 / 75 (q(a) < 2) |

test_model: 13 pass, then the T2 regression fails (rms 12.6 against 9.6).

**The jump in the unstabilized end-time rms (2.6 → 3.2–3.5 ms) was not the camera refit.** Evaluating stage
position's 14 shots (`_end_one`, flux quench off):
- with `br_stray_rel` 0.041 and `g_vertical_mT` −0.019 put back, the rms changes by at most 0.1 ms, on every set;
- the density/wall refit lowered it (original 3.46 → 3.26 ms);
- the cause is the Session f_imp factors of the round-3b failure term. `joint_terms` evaluated the position shots
  with them (`shot_params(..., impurity=True)`), always with the factors the previous fit had saved. Session 4808's
  factor e^1.1 ends #55064 4–5 ms early (30.3 against 34.3 ms; measured 39.0). Without the factors the original
  constants give exactly the stored 2.57 ms / J_pos 3.63, and joint3b's give 2.61 ms. With joint3b's own factors,
  #54785 ends on "position lost" at 53.0 ms instead of 60.8.

The new objective removes this: the position term runs without Session impurity factors, and stage joint now empties
`session_log_f_imp` for 0D.

### 3. The within-Session spread (diagnosis)

`analysis/spread_diag.py` runs the repeat recipe (#55105–#55118) and records each copy's draws and outcome.
- On the burnt-through repeats the measurements are Ip max p10/50/90 6.63/7.57/8.57 kA and Ip(20 ms) 5.87/6.47/7.12.
  The joint3b model gives 4.36/7.34/9.82 and 2.87/6.25/7.35.
- The f_imp draw (`f_imp_sigma` 1.23) sets the spread (correlation with Ip max −0.86). The draw that made the
  failures also set the flat-top Zeff.
- 34 % of the copies ended on q(a) < 2: late, clean, high-Ip copies with a column shift of 0.12–0.33 a. No repeat did.
- The measured failures (21 %) are fast quenches in the ramp-up, at 1.1–1.8 kA and 4.5–6.5 ms.
- A transient impurity excess (`tau_imp_shot`) was tried. It makes 15–20 % failures only by denting the survivors'
  ramp-up, so it stays off (0).

Model change (0D only; the 1D switch paths are unchanged):
- `gm/plasma.py`: a fast-quench hazard `hazard_startup` over the first `t_hazard_startup` (8 ms, assumed) once Ip has
  passed 1 kA. End reason: "fast quench in the ramp-up (random)".
- `calibrate.py` stage joint:
  - `joint_spread_term`: the half-widths p50 − p10 and p90 − p50 of Ip max and of Ip(20 ms) against the measured
    repeats, 0.4 kA each, plus a penalty above 5 % q(a) < 2 ends;
  - `hazard_startup` joins the fitted names;
  - the Session failure term fits a factor on `hazard_startup` (`session_log_hazard_startup`,
    `hazard_startup_sigma_session`) instead of on f_imp. It is analytic in the factor (`_joint_fail_sims`).

### 4. The new joint fit, and two fixes it needed

- **Run 1** (12 min, 86 evaluations) ended with every Session factor at ~0, and every Session failing ~27 % where
  0–43 % were measured. The empirical-Bayes update of the Session spread (rms of the posterior modes) collapses to its
  0.1 floor when the knob is weak: the se of w is 0.4–0.8 per Session for the hazard, against much less for f_imp.
  For the hazard knob only, the update is now EM on the grid (σ² = mean posterior E[w²]). The f_imp path (1D, joint3b)
  is unchanged.
- **Run 2** (same constants, EM factors) did not move. The objective jumped by ±10 between neighbouring constants:
  `run_many` draws every copy from one shared stream, so a copy that lives longer reshuffles the draws of all later
  copies. A change of `kappa_sat` alone moved the failure fraction 0.263 → 0.192. `run_many(per_copy=True)` now
  gives each copy its own stream (`SeedSequence(seed).spawn(n)`). Only 0D stage joint uses it (`_joint_mc`,
  `_joint_fail_sims`). Every other caller (validation, builds, rank_mc, 1D) keeps the shared stream.
- **Run 3** (16 min, 125 evaluations), final:

| constant | original | joint3b | final |
|---|---|---|---|
| `kappa_sat` | 0.4 | 0.5 | **0.65** |
| `c_shift` | 1.0 | 1.0 | **1.15** |
| `Lz_peak` [W m³] | 1.34e-31 | 1.34e-31 | **2.70e-32** |
| `f_imp_sigma` | 1.23 | 1.23 | **0.370** |
| `hazard_base` [1/s] | 3.23 | 3.23 | **0.720** |
| `phi_quench` / `phi_quench_w` [V s] | 0.181 / 0.0104 | 0.185 / 0.007 | **0.175 / 0.0086** |
| `hazard_startup` [1/s] (new) | – | – | **30.0** |
| Session spread | f_imp 0.54 | f_imp 0.73 | f_imp 0; **hazard 0.53** |

Session hazard log factors (reference 4812 = 0) range from −0.40 (4813) to +0.75 (4808).

Terms before → after (run 3; per-copy streams): J 68.7 → 36.4; position 5.18 → 2.71; scatter 9.88 → 2.61; termination
6.17 → 2.06; Session failures 37.0 → 28.1; spread 10.5 → 0.96.

**Goals**, on the fit's seeds and, in brackets, on 240 independent copies (`spread_diag`; its measured set is the 10
repeats ≥ 30 ms):

| goal | measured | final |
|---|---|---|
| Ip max p10/50/90 [kA] | 6.63/7.57/8.57 | 6.42/7.28/8.45 (6.44/7.36/8.50) |
| Ip(20 ms) p10/50/90 [kA] | 5.87/6.47/7.12 | 5.76/6.25/6.80 (5.77/6.29/6.81) |
| repeat failures (< 10 ms), 15–25 % | 21 % | 19.6 % (15.8 %) |
| q(a) < 2 ends of the burnt-through copies, ≤ 5 % | 0 | **8.8 % (12.9 %)**: not met |
| unstabilized end rms, ≤ 2.5 ms | – | **2.54 ms**: just over |

- **Spread.** The spread is near the measured spread. The level is 0.2–0.3 kA low, which the spread term does not
  score.
- **The q(a) < 2 ends are the column shift.** With `c_shift` 0 they fall to 0 %. Without the f_imp draw they fall
  to 9.5 %. They are held by the position constraint, which wants `c_shift` ~1.
- **Other terms.** The termination term is met except Ip 1 ms before the end, which is 5.04 kA against 4.50 kA
  measured. The share of time the repeats spend inside the 10–90 % band fell 0.89 → 0.76, because the band is
  narrower.

### 5. Checks on the final constants (`checks_task2_joint_spread/`)

Held-out validation (107 shots, 24 copies; paired on the 102 with plasma):

| | original | no probe | joint3b | final |
|---|---|---|---|---|
| Ip rms (median) | 1.107 kA | 1.106 | 1.181 | **0.893** |
| U_loop rms (median) | 2.01 V | 1.85 | 2.09 | **1.49** |
| end time (median / abs) | +4.1 / 4.9 ms | +3.7 / 5.1 | +5.7 / 5.9 | +5.2 / 5.6 |
| model failures (measured 4.7 %) | 14.1 % | 10.3 % | 10.0 % | 10.6 % |
| calibration shots Ip rms | 1.86 kA | 1.59 | 1.21 | 0.95 |

**The lower medians are not a per-shot gain.**
- Against "no probe", Ip is better on 54 shots and worse on 46 (p 0.48); U_loop 47/52. The gain is in the upper
  quartile of Ip rms (2.03 → 1.39 kA).
- Against joint3b, Ip is 59/41 (p 0.09) and the end time 61/33 better (p 0.005).
- The probe group (34 shots, scored, not fitted): Ip rms 2.37 kA, bias −1.87 kA.

Breakdown failures (< 10 ms): the model gives 0.16–0.33 per bin (joint3b 0.13–0.24); measured 0.21–0.81. 3 of 10 bins
are within the binomial error (joint3b 1).

Flat-top lines (`build_flattop.py --design`; Monte Carlo 40 copies):

| | before joint (round 3) | joint3b | final |
|---|---|---|---|
| T2 nominal rms / flat-top p-p | 18.2 / 0.56 % | 18.6 / 0.54 | 19.5 / 0.50 |
| T2 MC flat-top p-p median / p90 | 10.4 / 21.2 % | 11.4 / 19.4 | **1.3 / 5.1** |
| T2 MC flat-top mean p10–p90 | 5.18–7.56 kA | 5.58–7.95 | 5.96–6.63 |
| T2 MC start failures / q(a) < 2 ends | 4 / 12 of 40 | 2 / 14 | 6 / 0 |
| T2r MC flat-top p-p median / p90 | 13.7 / 21.5 % | 9.0 / 22.9 | 3.0 / 7.3 |
| T6 MC flat-top p-p median / p90 | 9.3 / 17.9 % | 8.6 / 16.5 | 1.3 / 6.8 |

- **Why the flat-top numbers moved.** The flat-top Monte Carlo numbers moved because the f_imp draw no longer sets
  the flat-top Zeff (`f_imp_sigma` 1.23 → 0.37). The copies' plateaus differ less, and the line holds them.
- **Start failures** are now all ramp-up fast quenches. `build_flattop.py` and `build_phase6.py` now count the end
  reason "fast quench in the ramp-up" as a start failure. Before, those copies were counted under neither.

Phase 6 (long pulses, `build_phase6.py`):
- All B lines except B1ref end nominally on q(a) < 2, earlier than before. B2 / B5 / B7 run 55.8 / 78.1 / 65.9 ms,
  against 79 / 99 / 89 (original) and 59 / 84 / 75 (joint3b).
- In the Monte Carlo, 25–32 of 40 copies end on q(a) < 2.
- Start failures are 6–10 of 40.
- `c_shift` (1.0 → 1.15) and `kappa_sat` (→ 0.65) moved; not separated constant by constant.

The T2 regression numbers in `test_model.py` are updated to the final constants: rms 12.36 %, flat rms 8.87 %, flat
mean 8.08 kA, t below 10 % 55.6 ms. test_model passes 25/25.

### 6. Can the Monte Carlo rank the flat-top variants now? (`analysis/rank_mc.py`, 120 copies, shared seed)

`results/history/rank_mc_after_joint_spread_2026-12-02.json` against `rank_mc_before_2026-12-01.json`; flat-top
peak-to-peak, paired against A0 (Ki 0):

| variant | before: completed, median diff [ci90] | final: completed, median diff [ci90] |
|---|---|---|
| A3 Ki −1/4 | 0.47, +1.6 [−2.5, 7.7] | 0.82, +0.05 [−0.33, 0.49]: not resolved |
| A4 Ki −1 | 0.51, +10.5 [2.1, 14.8] worse | 0.86, +2.2 [1.1, 3.5] worse |
| B0 second AE Techron, Kp −4096 | 0.55, −1.0 [−4.1, 0.6] | 0.89, −0.64 [−1.6, −0.17]: **better** |
| B1 B0 with Ki −1 | 0.48, −1.2 [−3.7, 0.3] | 0.78, −0.86 [−1.9, −0.31]: **better** |

- **What the Monte Carlo now resolves.** It now separates the second AE Techron (B0, B1 better than A0) and Ki −1
  (worse). It cannot tell Ki −1/4 from Ki 0: the difference is under ±0.5 % peak-to-peak.
- **Why the intervals are narrower.** With the narrower within-Session spread, 80–90 % of the copies complete the flat
  top, against about 50 %. The paired 90 % intervals are 2.5–12 times narrower.
- **Not checked.** B1 against B0 (Ki −1 with the second AE Techron) is not compared directly.

**The 4.6 ms burn-through pulse** (480 copies per wall, gains 0, no position; a scratch script, nothing written to `results/`):
- On the joint3b constants the pulse already did not lower failures: 10.0 % with it, 9.4 % without, 17.5 % braking.
  The "13 % → 9 %" of the round-3 note no longer held.
- On the final constants every failure is the coil-independent ramp-up hazard: 17.0 % with the pulse, 17.5 % without,
  14.6 % braking. Agent A's expectation holds: the model gives the pulse no burn-through benefit.
- The braking case is lower only because braking delays Ip past 1 kA, which shortens the hazard window: an artefact of
  the window, not a benefit.
- The comment in `build_flattop.py` says so. The pulse stays in the lines.

### Open

- **q(a) < 2 ends.** 9–13 % of the long repeat copies, 25–32 of 40 on the phase-6 lines. These come from the column
  shift model (`c_shift`), which the end times of the unstabilized shots hold. A position measurement (IMPROVEMENTS
  item 8) is what would separate them.
- **Failure skill.**
  - Model failures on held-out shots: 10.6 % against 4.7 % measured.
  - The Session hazard factors span 0.67–2.1× and reproduce the Session ordering only partly. The model gives 11–35 %
    per Session where 0–43 % were measured.
  - `t_hazard_startup` (8 ms) is assumed.
- **Not verified.** Agent B's `calibrate.py wallgas`, started 21:30:46, read run 2's 0D constants, not the final ones
  (`results/agent_A_status.txt`).

## 2026-12-02 (later): the position model and the q(a) < 2 ends

0D only. Nothing touched the machine (data: read-only GETs of `shotdir/<N>/` for 714 legacy shots). Backups and logs
in `results/history/`: `fitted_0d_before_aeff_2026-12-02.json` (before), `fitted_0d_aeff_after_plasma1.json`,
`plasma_0d_aeff_2026-12-02.log`, `joint_0d_aeff_2026-12-02.log`, `joint_0d_aeff_qa2penalty_aborted_2026-12-02.log`.

### 1. A radial measurement from the legacy limiter Mirnov coils? No (`analysis/legacy_mirnov.py`)

The Conductor era records no radial position, and the camera's radial centroid did not follow the Mirnov r on #53022.
The legacy shots #50000–#54648 often ran the four limiter Mirnov coils (b = 93 mm) next to the cameras, so the test
was repeated on all of them: 1286 shots ran the coils; 714 were fetched (plasma ≥ 15 ms, unstabilized ≥ 8 ms, and
127 vacuum shots). The coils are integrated to B, with each coil's toroidal-field pickup fitted before breakdown.

- **Coil health.** On a healthy coil, B / (μ0 Ip / 2π b) is about 1 for any shift a column can have; the pair mean is
  insensitive to the shift. Of 497 plasma shots with all four coils, **64 are healthy**. On **197**, all four coils
  read about 1 % of the expected field (disconnected; whole blocks, e.g. every shot from #53960 on, including all the
  unstabilized #54xxx shots). The rest have one or more coils at 20–60 % (gain faults, not shift).
- **Camera vs Mirnov on the 64 healthy shots.** Radial correlation median 0.10 (33 % of shots above 0.5), vertical
  −0.01. The two agree within short blocks (#53942–#53958: r and z correlation ≈ 0.9) and disagree or flip sign
  elsewhere. So neither is a radial measurement across shots.
- **What the healthy shots do say (a scale only).** With the radial stabilization on, |r| ≤ 10–15 mm through the shot
  (#533xx–#535xx). In the #502xx block (stabilization not recorded, 9–10 kA), +20–30 mm early and +10–20 mm at the peak.
  The model's nominal repeat recipe has 16–19 mm at 9–17 ms: the same size.
- The legacy shots cannot be replayed reliably either: a year older than the calibration, with the stabilization
  state unrecorded in the healthy #502xx block.

`results/legacy_mirnov_census.json` holds the per-shot coil ratios and the healthy shots' correlations. The fetched
data (120 MB) go to `data/legacy_mirnov/`, which is not under git.

### 2. The model's q(a) < 2 ends are the measured late ends (`analysis/late_ends.py`)

The goal "≤ 5 % of the burnt-through copies end on q(a) < 2" rested on "no measured repeat ended that way". Ip
cannot tell a q(a) < 2 end from a flux quench: both are a fast drop. On what is measured (constants before this
entry, 240 copies of the repeat recipe):

| | measured (11 repeats that burnt through) | model |
|---|---|---|
| late, high-current ends (≥ 57 ms from ≥ 6 kA) | 3 of 11 (27 %): #55107, #55114, #55118 | 37 of 199 (19 %) |
| their end time | 59.1–62.6 ms | q(a) < 2 ends: 59.3–63.5 ms (p10–p90) |
| Ip 1 ms before the end | 6.6–7.0 kA | 6.8 kA (median) |
| q_nom there (nominal radius) | 3.6–3.8 | 3.5 (median) |

At q_nom 3.6, q(a_eff) < 2 takes a 22 mm outward shift. In the model these copies lose the radial coil's support as the
recipe's radial waveform ramps 16 → 0 V over 50–65 ms, with Bt down to 0.25–0.29 T. The column moves 15–20 mm outward
in the last 5 ms. Their core flux at the end (0.156–0.172 V·s) is just below the median quench flux, so a quench would
follow within a few ms anyway. The long-discharge report of 29 Nov said the same ("the column then reaches the
limiter, just where the measured records end").

So the model has, if anything, slightly too few of these ends, not too many. The q(a) < 2 penalty of stage joint is
dropped (`JOINT_QA2_FREE` 0.05 → 1.0). The end-time and Ip-before-end terms score these ends from the measurements.

### 3. Should the resistance follow the column? Tested, not adopted (`aeff_model`, default 0)

The model shrinks the column to a_eff = a (1 − shift) for q(a) but kept the nominal radius for the resistance
(`gm/plasma.py`: "a displaced column keeps its current channel"). Geometrically the current flows inside the
limiter-bounded surface, so `aeff_model` 1 scales the Spitzer resistance by (a / a_eff)². Then the measured Ip and U_loop
of every fitted shot see the shift: a constraint from data already in hand. Stage plasma now keeps the shift on with it
(`calibrate.no_end`; before, its `NO_END` also set `c_shift` 0, so the plasma fit never saw the position model). Stage
joint then also fits `kappa_iron` and `g_radial_mT`, with stage plasma's χ² as a term and C_tau profiled at every
evaluation.

- **Profile** (constants before this entry, one common confinement factor re-optimised): stage plasma's χ² 194 at
  `c_shift` 0, 197 at 0.5, 203 at 0.8, 210 at 1.15, 219 at 1.5. The data prefer a smaller shift, but confinement
  absorbs most of it.
- **Refit** (stage plasma → stage joint, 175 evaluations, 62 min → stage plasma): the radial constants did not move.
  Every step in `kappa_iron` (±0.05) or `g_radial_mT` (±0.05) was worse on both the end times and the electrical term.
  `c_shift` 1.15 → 1.19, `kappa_sat` 0.65 → 0.66; unstabilized end rms 2.60 ms. C_tau rose 4.8 → 8.0 to make up for the
  shift's resistance, and `q_exp` went 0.28 → −0.07.
- **Held-out validation** (107 shots, 24 copies), before → `aeff_model` 1: Ip rms 0.89 → 0.92 kA (42 shots better, 59
  worse, p 0.11), U_loop 1.49 → 1.41 V (59/42), end +5.2 → +6.1 ms (39/52). Calibration shots: Ip 0.95 → 0.80 kA. Probe
  group (34 shots, not fitted): Ip rms 2.37 → 1.63 kA, bias −1.87 → −0.99 kA.
- **Why not adopted.** The raised C_tau moves the uncertain position model into the current of every design: on the
  fixed T2 command the flat top runs at 8.95 kA instead of 8.08 (coil saturated 29 ms), because shaped position
  waveforms keep its column centred, while the fitted shots' model columns were shifted. That ~0.9 kA rests on a shift
  that has never been measured. On the repeat recipe, after the re-level, Ip max p90 is 8.97 kA (measured 8.61), and 31 %
  of the long copies end on q(a) < 2. With no held-out gain to set against it, the switch stays at 0. Its constants
  are kept in `results/history/fitted_0d_aeff_final_not_adopted_2026-12-02.json`, with logs and checks in
  `checks_aeff/`.

### 4. Stage joint without the q(a) < 2 penalty (original model)

Rerun of stage joint on the constants before this entry, `aeff_model` 0 (85 evaluations, 15 min,
`joint_0d_noqa2_2026-12-02.log`). It moved only Monte Carlo constants: `f_imp_sigma` 0.370 → 0.500 and `hazard_base`
0.720 → 0.636 /s. J 36.9 → 35.3, from the scatter and Session-failure terms. The position constants stay
(`kappa_sat` 0.65, `c_shift` 1.15): the end times hold them, not the penalty. Adopted
(`fitted_0d_after_joint_noqa2_2026-12-02.json`).

| goal (repeat recipe, 240 independent copies unless noted) | measured | before | now |
|---|---|---|---|
| Ip max p10/50/90 of the copies that burnt through [kA] | 6.82/7.68/8.61 | 6.44/7.36/8.50 | 6.37/7.36/8.66 |
| Ip(20 ms) p10/50/90 [kA] | 5.94/6.49/7.12 | 5.77/6.29/6.81 | 5.71/6.29/6.84 |
| failures (< 10 ms) | 21 % | 15.8 % | 15.8 % |
| long copies ending on q(a) < 2 | 3/11 end late from high Ip (§2) | 12.9 % | 14.9 % (no longer a goal) |
| late, high-current ends (≥ 57 ms from ≥ 6 kA) | 3/11 (27 %) | 19 % | 21 % |
| unstabilized end rms (stage joint) | ≤ 2.5 ms wanted | 2.54 ms | 2.54 ms: still just over |
| ends p10/25/50/75/90 [ms] (stage joint's seeds) | 44.2/49.8/54.3/59.5/62.4 | 43.3/50.8/55.5/59.5/61.8 | 43.3/50.4/55.9/59.4/61.4 |
| Ip 1 ms before the end, median (stage joint) | 4.50 kA | 5.04 kA | 4.98 kA |

### 5. Checks (`results/history/checks_noqa2/`)

- `test_model.py`: 19/19 pass (the T2 regression unchanged: it is a nominal run, and only Monte Carlo constants moved).
- `validate.py --mc 24`: every nominal number identical to the previous entry (held-out Ip rms 0.893 kA, U_loop
  1.49 V, end +5.2 ms). Model failures 10.6 → 11.0 % (measured 4.7 %), PIT mean 0.325 → 0.303.
- Stage breakdown (report): unchanged, 3 of 10 bins within the binomial error (model 15–32 % per bin, measured
  21–81 %; IMPROVEMENTS item 10 stays open).

### 6. The probe group's low Ip is mostly Session 4815's wall (IMPROVEMENTS item 18)

Of the 34 probe shots, Session 4814's 16 have a model Ip max 18 % ABOVE the measured, which a probe acting as a second
limiter would explain. Session 4815's 18 (16 of them "Techrons-OFF") have half the measured Ip max: 4.45 kA against
8.3–9.5 kA. Their ends are right (29 ms against 27–28.5 ms). Session 4815's wall inventory, 44.3e18 m⁻³ against the
17.5e18 median, comes from only 2 density shots, because the probe shots were left out of stage density. With the median
inventory, #55160 and #55170 reach 6.9 kA (measured 8.6–8.9) and #55156 reaches 5.8 kA instead of 4.3 kA (measured 6.2).
So most of the group's −1.87 kA bias is that Session's wall state, not the probe. Item 18's plan should start by
letting the probe shots' interferometry back into Session 4815's wall inventory.

### Items 5 and 6 of the next-steps list

Both were already done on 2026-11-30 (README P1 table). `gm/fpga.py` uses 1.34 ± 0.05 A per count of Ip + Ich,
measured from the DAC A of 15 closed-loop shots and checked against DAC B. `test_model.py`
`test_fpga_model_matches_the_1_3_0_rtl` replays 36 stored 1.3.0 RTL traces (`data/rtl/`, harness in
`tools/rtl_1.3.0/`): within 0.52 % of full scale.

### 7. Outputs rebuilt (item 2 of the next steps)

On the adopted constants: `build_flattop.py --design --grid --ki --whatif --range` (every flat-top study),
`build_phase6.py` (now also writes `results/phase6_section_table.md`; `--section` alone rewrites it from
`results/phase6.json`), `run_proposal.py --n 60`, `build_report_data.py`. `report/flattop-data.json`, `report/data.json`,
`results/proposal.{json,md}`, `results/flattop*.json` and `results/phase6.json` are rebuilt. The text of
`report/golem-flat-top.html` and `report/golem-long-discharge.html` was edited to match (copies of the previous pages in
`results/history/`); both render with no script errors and every table fills. `results/phase6_section.md` has the new
predictions table and corrected effects: paste it over the Phase 6 section of `pid-long-discharge-proposal.md` (not in
this folder). Not rerun: `results/bias_sensitivity.json` (29 Nov, no generator in this folder), labelled as such on the
page. Publishing the pages again is the user's call.

| report number | was on the page | now | why |
|---|---|---|---|
| flat top, T6 nominal / shot-to-shot mean (worst) / doubled | 0.6 / 1.8 (2.1) / 3.8 % | 0.45 / 1.1 (1.6) / 2.3 % | the pages were from the round-3 model (1 Dec); the joint refit of 2 Dec changed the reference plasma (`kappa_sat`, `c_shift`, `Lz_peak`, `phi_quench`) |
| flat top, T2 | 0.56 / 1.8 (2.5) / 5.0 % | 0.50 / 1.25 (1.95) / 3.5 % | as T6 |
| second AE Techron + Ki −1 | 0.8 (1.1) / 1.8 % | 0.5 (0.8) / 1.8 % | as T6 |
| Ki −1 at 150 A (mean bend) | 8.0 % | 4.5 % | as T6 |
| R0 on Session 4812's wall vs #55118 | 0.8–0.9 kA low, quench 4.5 ms early | same plateau (7.34 / 7.33 kA), quench 5.5 ms early | as T6 |
| T2 Monte Carlo level p10–p90 | (spread "twice the machine's") | 6.04–7.01 kA, 82 % complete the flat top | the spread objective (2 Dec) and `f_imp_sigma` 0.50 |
| re-breakdown margin after the quench | 0.36–0.59 | 0.69–0.89 (two proposal lines reach 1.00) | the refitted circuit and plasma |
| today's limit (long-discharge page) | ≈ 60 ms, the position waveforms | ≈ 50 ms, the flux quench | the quench of P1 item 2 and the refits since 29 Nov |
| Phase 6 B1ref / B1 / B2 | 61 / 74.5 / 77 ms | 50 / 52 / 56 ms, B1 and B2 on q(a) < 2 | as above; the biased lines now end on the column 13–28 ms before their flux runs out |
| Phase 6 B5 / B6 / B7 | 103 / 108 / 98 ms | 78 / 83 / 66 ms (q(a) < 2) | as above |
| Phase 6 burn-through failures with bias | 0–1/40 | 6–11/40 (9/40 without) | start failures are now the ramp-up hazard, which the coil does not change |
| vacuum B0b swing / core at t_cd | 0.315 / −0.101 V·s | 0.293 / −0.085 V·s | circuit refit of P1 item 1 |

### Open

- **Radial position.** Nothing in the archive measures it. Shots with the limiter Mirnov coils reconnected (all four
  reading about μ0 Ip / 2π b) would settle `c_shift` and the q(a) < 2 ends. Most useful: long shots with and without
  the radial waveform's late ramp-down. Until then the unstabilized end rms stays at 2.54 ms (≤ 2.5 wanted), and the
  Phase 6 lengths after the bias are set by an uncalibrated column.
- **The model quenches #55094's recipe 6 ms early** (53.4 against 59.4 ms) and runs #55075 15 ms long; held-out ends are
  +5.2 ms late in the median. The quench flux is fitted on one Session.
- **Burn-through failures** (item 10): 3 of 10 bins; model 15–32 % per bin, measured 21–81 %. Held-out: 11 % model
  against 5 % measured.
- **Probe shots** (item 18): start with Session 4815's wall inventory (§6).
