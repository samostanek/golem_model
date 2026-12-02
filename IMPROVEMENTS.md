# GOLEM model: improvements to implement

A work list for an agent improving `golem_model/`. It comes out of the long-discharge study (`build_phase6.py`, `report/golem-long-discharge.html`) and the flat-top study (`build_flattop.py`, `gm/trapezoid.py`, `report/golem-flat-top.html`, 2026-11-30). Each item says why it matters, the evidence, what to change, and when it is done. Items are in priority order: P1 items change the current-control designs the reports propose; P2 items widen what the model can be trusted for; P3 items are completeness and engineering.

## Ground rules

- **Nothing touches the machine.** Data come only from read-only HTTP GETs of `golem.fjfi.cvut.cz/shotdir/<N>/`, through `fetch_shots.py` or the same pattern. Never run `Dirigent.sh`, `Cn`, `Conductor.sh`, `upload_fpga_*.sh` or anything in `/tG/Dirigent` (KB `00-agent-rules/safety-and-authority.md`).
- Model only bitstream 1.3.0 for the real_time_pid (130 ms window, K1 fixed); the studies no longer consider earlier builds.
- Work in English. Record each constant's source and kind (nominal, measured, derived, fitted, assumed) in `gm/params.py`, as the file already does.
- Python: a venv with numpy, scipy, matplotlib, requests (README "Quick start"). `golem_model/` is not under git; keep a dated entry per change at the end of `README.md`.
- **Baseline first.** Before changing anything, run and save the current numbers. After each item, rerun them and report the difference:
  - `python test_model.py` (pytest-style asserts);
  - `python calibrate.py` stage reports in `gm/fitted.json` (`circuit_rms_V`, `plasma_rms_by_shot`, `aux.rms_V`, `position.unstabilized_rms_ms`, `scatter`);
  - `python build_flattop.py --design` (T2's rms 2.68 %, flat top 0.88 % rms, below 10 % at 62.5 ms; Monte Carlo level 7.30–7.69 kA) and `python build_phase6.py`.
  A change that improves its own target but moves these numbers a lot needs a note on why.

## P1: items that change the control designs

### 1. The late phase: when the core runs out of flux

**Why.** The ramp-down of every flat-top line is timed by when the transformer runs out of flux. The model says about 41 ms (plateau falls 3 %). #55094 and #55118 held their current about 10 ms longer.

**Evidence.**

| Ip [kA] | 45 ms | 50 ms | 55 ms |
|---|---|---|---|
| #55094 measured | 7.5 | 7.0 | 6.4 |
| #55118 measured | 7.5 | 6.9 | 6.4 |
| #55105 measured | 5.5 | 4.3 | 2.6 |
| model, #55094 recipe | 6.2 | 4.9 | 3.2 |
| model with φ_s = 0.145 (fitted: 0.125) | 6.7 | 5.8 | 4.4 |

#55094's plasma fit is the worst of the six (1.84 kA rms, `gm/fitted.json`). The likely bias: `calibrate.py` `replay()` drives the transformer with the measured Ip but leaves the AE Techron winding open (`tr.step(H, "prescribed", ...)` with no `I_aux_cmd`). Yet #55094 and #55108, both in `CIRCUIT_SHOTS`, ran the open-loop waveform (about 147 A from 18 to 55 ms). The core parameters were fitted with that winding's ampere-turns missing.

**What to do.**
- Refit `stage_circuit` with the AE Techron current imposed: the scope record for 54969–54984 (`scope_record`), and the waveform × `awg_volts_per_unit` × `amp_gain_A_per_V` for the open-loop shots. Then refit `stage_aux` and `stage_plasma` in turn, or fit circuit and aux jointly.
- Fit up to `t_end − 0.7 ms` on every long shot, so the late phase weighs in.
- Try a per-shot remanent flux `phi0` (a nuisance parameter in the fit). If it explains #55094 vs #55105, give it a distribution in `gm/montecarlo.py`.
- Compare the model's ∫U_loop to plasma end with the measured 0.18–0.21 V·s (KB `golem/transformer-and-current-drive.md` §9, conflict C-70).

**Done when.** Ip within 0.7 kA rms from 40 ms to `t_end − 1 ms` on #55094, #55118 and #55105 together, and vacuum shot #55009 (not in the fit) is still reproduced.

### 2. How long shots end

**Why.** In the model, a shot that runs out of flux ends softly: Ip decays below 300 A. Real long shots end with a quench from 6–7 kA in about 0.2 ms (#55094 from 6.6 kA at 59 ms; KB `physics/safety-factor-mhd-disruptions.md`: t80→t20 0.17–1.46 ms over 238 Conductor shots). So the model is optimistic about how gently a shot can be brought down, and its end time is deterministic.

**What to do.** Add an empirical termination to `gm/plasma.py`: a hazard that grows as the core saturates (core_ratio), as U_loop falls below the resistive voltage, or as Te falls. Fit its form to the end times and pre-quench currents of the Conductor-era long shots (`PlasmaDetection/Results/t_plasma_end` and Ip 1 ms before it). Keep the soft decay as one possible outcome, not the only one.

**Done when.** For the repeat set #55105–#55118, the model's end times have the measured median (46 ms, now 59.5 ms) and spread, and the Ip just before the end matches within 1 kA in the median.

### 3. Shot-to-shot scatter beyond the start

**Why.** `gm/montecarlo.py` varies the wall (`f_imp`), the bank voltage (±2 %) and random disruptions. It reproduces the burn-through failure rate, but not the late-phase spread: #55094 and #55105 were the same recipe in the same session, yet held 6.4 vs 2.6 kA at 55 ms. The flat-top report's level spreads and Monte Carlo bands are therefore too narrow late in the shot.

**What to do.** After item 1, add the parameters that explain the difference: remanent flux, and a slow drift of impurity content during the shot. Refit `stage_scatter` against the Ip(t) envelope of the repeat set (10th, 50th and 90th percentile curves), not only the duration quantiles.

**Done when.** The measured repeats lie inside the model's 10–90 % band for at least 80 % of the time from 5 ms to their end, and the burn-through failure rate stays at 15–25 %.

### 4. The AE Techron when the core is near saturation, and its limits

**Why.** The effective coupling (`N_aux = −10.6`) was fitted on shots 54969–54984, which ended at about 25 ms, with the core below 0.12 V·s. The flat-top feed-forward does its hardest work at 43–64 ms, with the core at 0.16–0.20 V·s (drive to −130 A, then swing back). Also, `amp_v_max = 300 V` and `amp_i_max = 160 A` are assumed. The model's #55094 recipe already reaches the 300 V limit (`Vaux_max_V`), and T2 peaks at 143 A.

**What to do.**
- Check whether the lumped model's coupling falls with saturation as it should. Look at U_loop's response to a coil-current step at φ = 0.05, 0.12 and 0.18 V·s.
- Look up the AE Techron model's pulse rating and compliance in the KB or wiki (`/tG/www/wikiraw/Infrastructure/Current-Stabilization/`), and replace the assumptions.
- Once 1.3.0 shots with the stabilization scope exist (DAC A, `aetechron_current_monitor_v`), add a stage `aux_late` that fits the coupling from 30 ms on.

**Done when.** The coupling is either confirmed constant to within 20 % or given as a function of φ, with its source, and the amplifier limits carry a source.

### 5. Rogowski counts to amperes

**Why.** The PID setpoint is in Rogowski counts, and the model assumes 1.2 A per count (`gm/trapezoid.py` `A_PER_COUNT`, `gm/fpga.py` `PidConfig.amps_per_count`). Conductor's own README calls the scale unestablished. At +10 %, the flat-top study's PID holds 7.9 kA instead of 7.5 kA.

**What to do.** From shots that recorded `SignalLab_I_p` (DAC B at 0.204 mV/A, `conductor/modules/infrastructure/real_time_pid/README.md`, the stabilization capture) next to BasicDiagnostics `Ip.csv`, fit counts per ampere. Check whether the reconstruction includes the chamber current; the model says DAC A fits better with Ip alone.

**Done when.** `amps_per_count` is a measured value with its uncertainty and source shots, and `A_PER_COUNT` imports it instead of repeating it.

### 6. The FPGA model against the RTL

**Why.** `gm/fpga.py` evaluates the bitstream once per 25 µs step, not every 8 ns. It approximates Kd by telescoping and uses Ki's /2^18 accumulator in floating point. The flat-top lines lean on the output integrator, saturation (the 1.3.0 K1 fix) and the 130 ms window. Ki matters too: its smallest nonzero value (±1) is already a strong double integral. The flat-top study's Ki comparison (`results/flattop_ki.json`: Ki −1 steadies the level but holds the coil at 150 A for about 20 ms) rests on this accumulator being right.

**What to do.** Feed the same canned Rogowski waveforms (step, ramp, a recorded Ip) to the students' testbench (dirigent branch `pid-v1.3.0`, `rtl/current_stab/pid_block.sv` and the top level; the 1.3.0 benches already run under Verilator) and to `Fpga.step`. Compare the DAC A traces for Kp ∈ {−1024, −4096}, Ki ∈ {0, −1, −2}, with and without feed-forward, through saturation and the window end. Add the comparisons as tests in `test_model.py` with stored RTL traces, so the tests need no Verilator.

**Done when.** DAC A from the model is within 1 % of full scale of the RTL over each canned case, or the model is corrected until it is.

### 7. The shape of the ramp-up

**Why.** The model's natural current rise is more curved than measured: 0.9, 3.1, 4.8 and 6.1 kA at 5, 10, 15 and 20 ms, against #55094's 0.4, 2.6, 4.9 and 6.7. The fitted feed-forward brakes hard at 8–19 ms to straighten the model's curve, so on the machine it is probably too strong.

**What to do.**
- Let the internal inductance evolve: either l_i(t) relaxing from a skin-current value with the resistive time (≈ 3.7 ms, KB), or a few-shell 1D current diffusion.
- Fit the density model (`fuel_fraction`, `tau_fuel`, now set by hand) to the cached interferometry (`data/*_ne.csv`: 54785, 55039, 55074, 55094, 55118) instead of to a single ~1e18 value.

**Done when.** Ip within 0.4 kA rms from breakdown to 25 ms on the `PLASMA_SHOTS`, with no worse fit after 25 ms.

## P2: wider trust

### 8. Position

**Why.** The position model is crude: `c_shift` comes from the end times of unstabilized shots, the radial coil gain from one shot (#55094), and the vertical channel is assumed. In the flat-top study every line ends with the column on the limiter at 0.6–1.6 kA, at the bottom of the ramp-down. Whether that is physical is unknown.

**What to do.** Calibrate the shift response on shots that measured position:
- legacy limiter Mirnov `Diagnostics/LimiterMirnovCoils/plasma_position.csv` (e.g. #53022, KB `golem/equilibrium-and-position-control.md` §4 and §8, including its systematic);
- Conductor-era fast cameras `FastCameras/Results/Camera{Radial,Vertical}Position.csv` (skip the junk header row).

Fit `c_shift`, `g_radial_mT`, `g_vertical_mT`, `br_stray_rel` and `shell_tau`.

**Done when.** The modelled r(t) and z(t) are within the measurement's systematic on at least five shots with position waveforms, and the unstabilized end times stay within 2.5 ms rms.

**State 2026-12-02 (README "the position model and the q(a) < 2 ends").**
- **No radial measurement exists to fit.** The legacy limiter Mirnov coils are healthy on 64 of 497 plasma shots;
  197 have all four coils disconnected, including every unstabilized #54xxx shot. On the healthy ones the camera
  agrees with them only in short blocks (`analysis/legacy_mirnov.py`, `results/legacy_mirnov_census.json`).
- **The q(a) < 2 "problem" was not one.** The model's q(a) < 2 ends match the 3 of 11 measured repeats that ended
  late from high current (59–63 ms, 6.6–7.0 kA, q_nom 3.6–3.8) as the radial waveform ramps down
  (`analysis/late_ends.py`). The ≤ 5 % penalty is dropped.
- **`aeff_model` 1 tested, not adopted.** The resistance follows the shifted column, which lets Ip/U_loop constrain
  the shift. It gave no held-out gain and raised the current of position-controlled designs by ~0.9 kA on an
  unmeasured shift.
- **Unstabilized end rms is 2.54 ms** (≤ 2.5 wanted); every move of the radial constants made it or the electrical
  fit worse.
- **What would settle it:** shots with the limiter Mirnov coils (or the MHD ring) reconnected and checked against
  the plasma current. Most useful: long shots with and without the radial waveform's late ramp-down, to show whether
  the column moves out when the waveform ramps down.

### 9. Higher current

**Why.** At 12–15 kA (#54785, #55039) the position model ends the shot far too early. The validity domain is Ip ≤ 9 kA.

**What to do.** After item 8, refit with those two shots included. **Done when** both are within 3 ms of their measured end.

### 10. Breakdown and burn-through

**Why.** The flat-top lines carry a drive pulse at 4.6 ms because, in the model, it cuts burn-through failures from about 17 % to under 3 %. That rests on the 0D burn-through and on the lognormal wall spread.

**What to do.** Gather U_cd, pressure, U_loop at breakdown and outcome for all Conductor-era shots (`conductor/discharge.json`: `parameters`, `outcome`; `PlasmaDetection`). Fit the failure probability against U_cd and pressure (KB: 273 V fails, 293 V works at 12 mPa) and compare with `run_many`.

**Done when.** The predicted failure fraction matches the measured one within its binomial error in at least three U_cd bins.

### 11. Confinement parametrization

**Why.** `C_tau` and `q_exp` are strongly correlated: changing `q_exp` alone from 2.2 to 1.5 drops the plateau from 7.5 to 2.6 kA, which is meaningless as a sensitivity.

**What to do.** Reparametrize τ_E around a reference q (τ_E = τ_ref · (q/q_ref)^x), so the two can be varied independently. Report the fit's covariance in `gm/fitted.json`.

## P3: completeness and engineering

12. **Runaway electrons.** They are absent, so the post-quench current tail (1–1.5 kA on #55094, #55118) is missing. A slow, low-density ramp-down may also favour them. Add a Dreicer plus avalanche population carrying part of Ip (KB `physics/runaway-electrons.md`).
13. **Breakdown after the plasma.** After the end, the model never breaks the gas down again. Coil steps after the plasma (on 1.3.0, the integrator's held current dropping at 130 ms gives 3.5 V for 0.4 ms) should be checked against the avalanche criterion.
14. **Shell and eddy currents.** There is one shell time constant. Add a second, slower one if item 8's data ask for it.
15. **Speed.** One 80 ms shot takes about 0.1–0.15 s in pure Python. The flat-top grid (48 fits) took about 20 min on 8 cores. Speed up the 6 × 6 `Transformer._solve` (closed-form or numba) and the plasma sub-cycling. In `fit_feed_forward`, compute the 13 finite-difference columns in parallel.
16. **Tests.** Add tests for `gm/trapezoid.metrics` (a synthetic trapezoid scores 0), `fit_trapezoid` (recovers a known trapezoid), and a regression test that `build_flattop.py`'s T2 numbers stay within a tolerance.
17. **Data coverage.** `fetch_shots.py` caches 47 shots. Extend it to every Conductor-era shot with current or position stabilization. When 1.3.0 is in use, also fetch each `real_time_pid` shot's stabilization capture (DAC A, AE Techron current, `SignalLab_I_p`).

## Added 2026-12-01

18. **A probe in the chamber.** Since 2026-12-01 every fit leaves out the shots with a probe at or inside the
    limiter radius (`calibrate.probe_shots()`, from the discharge comments). These are 45 shots:
    - the double ball-pen probe of Sessions 4783–4784 (#54814–54822, tip at r = 70–100 mm);
    - the EMTRAIC probe heads of Sessions 4814–4815 (#55137–55176, r = 67–80 mm; most with the AE Techrons off).

    The limiter is at 85 mm. Leaving them out cost 33 of 154 interferometry shots (stages density and wall, and
    session1d's ne) and 36 of 262 shots of the joint failure term. It also took most of the data of Sessions 4814
    and 4815. `validate.py` scores them as the group "probe". Future probe campaigns will add more of them.

    **What to do.**
    - Model the probe as what it does to the plasma: a second limiter at the tip radius r_p (a_eff = min(a, r_p)
      in q(a), the resistance, the volume and the column-shift end), and an extra particle and impurity source at
      the tip (recycling, sputtered probe material).
    - Read the tip radius per shot from the comment, or from the probe-positioning record if one exists.
    - Fit the extra terms on the probe shots, with the Session values fitted from that Session's shots without a
      probe. Where a Session has none, use the shots just before the probe campaign (4782, 4813).
    - Check against the "probe" group of `validate.py`. There (34 shots, median) the model's Ip is low: bias −0.46 kA
      in 0D, −1.01 kA in 1D round 5, −0.92 kA in 1D after step 1.

    **Done when.** The probe shots are no worse than the held-out shots in Ip and U_loop rms (paired by Session
    where possible), and putting them back into stages density and wall does not move the shared constants
    outside their 1σ.

## After the work

Rerun `build_report_data.py` and `build_flattop.py --design`. Update the two README result tables, and list which report numbers moved and why. Publishing the reports again is the user's call.

## Since 2026-11-30: the 1D plasma (legacy since 2026-12-02) and the research

The backlog above predates the 1D model. **The 1D model is legacy since 2026-12-02: future work is on the 0D model
only.** Its history, state at the freeze and open tasks (#4 ramp U_loop excess, #5 refit loop) are in
`legacy/model_1d/README.md`; the research findings in `docs/research/design-takeaways.md` (its §6 steps are 1D plans).
What rounds 4–5 left in the 0D model is summarised in README "rounds 4–5". Analysis scripts are in `analysis/` (1D ones
in `legacy/model_1d/analysis/`), earlier fits and validation runs in `results/history/` (1D ones in
`legacy/model_1d/results/history/`).

