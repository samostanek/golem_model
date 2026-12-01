### Phase 6: pre-bias the core with the AE Techron, release it at breakdown, brake (added 2026-11-29)

**Why.** Every long shot so far ended after ≈ 0.18–0.20 V·s of loop voltage, counted from a core that starts at
zero flux: the bank can only swing the core from 0 to saturation. Pre-biasing the core is standard practice on
iron-core tokamaks: STOR-M normally runs with a bias current and ran without it only "to obtain an earlier iron
core saturation" (Mitarai et al., PLASMA 2014, 21PA-001). On GOLEM the AE Techron winding can be the bias
winding. `waveform_FF` acts from the FPGA trigger (t = 0), whatever the gains, so the feed-forward can push the
core to *negative* flux before the Ecd bank fires. The shot then starts ≈ 0.09 V·s below zero, and the same
saturation limit leaves ≈ 45 % more flux.

**What the numbers rest on.**
- **Measured:** AE Techron 68 A/V (54969–54984), so `waveform_FF` = 8000 counts (2.15 V) drives ≈ 147 A.
- **Fitted:** the winding acts on the core as −10.6 effective turns (positive current = negative flux). The core curve was fitted on 0…+0.2 V·s.
- **Assumed:** the curve is the same on the negative side. Hysteresis and remanence are not modelled, and B0 measures them.

**Three effects in the model** (golem_model, `explore_bias.py`, `build_phase6.py`):
1. **More flux.** The bias drives the core to −0.10 V·s in vacuum (B0b), and to −0.088 V·s at breakdown in a plasma shot.
2. **Easier start.** Releasing the bias as the banks fire adds ≈ 2.4 V of loop voltage at breakdown. Burn-through failures drop from 9/40 to 0–1/40, and U_cd can go down to 220–260 V. A lower U_cd means a lower Ip and loop voltage, so the flux lasts longer.
3. **Braking helps; driving late does not.** Positive feed-forward through the flat top lowers the loop voltage. Driving with negative current once the bank fades raises Ip and ends the shot sooner (tested at 70–100 ms; every variant is worse than steady braking).

**Prerequisites** (on top of Phase 5):
- **Bitstream `1.3.0`** (proposed, not written): PID window **130 ms**, which fits the existing 24-bit counter and PWL time field (max 134.2 ms) without widening anything. K1 fixed: control + feed-forward saturates. Only B7, which mixes PID and feed-forward, strictly needs the K1 fix. B0–B6 run with Kp = 0, so control stays at 0.
- **Conductor:** `MAX_BREAKPOINT_MS` 75 → 130, with the version check of `time_field_problem` extended to 1.3.0.
- **Timing:** t_Bt = 34 800 µs and t_cd = 35 000 µs. The timed trigger sequence handles waits over 16 383 µs and is bounded at 10 s, so this is fine. Bt/Ecd/DAS trigger lines stay high for their 100 ms durations after their own delays.
- **Records:** MSO56 ≥ 170 ms by hand, and the PID scope ≥ 130 ms, so that the bias phase is on record. StandardDAS zeroes U_loop before t_cd: integrate the raw `loop_voltage_v` of `acquisition.csv` from t = 0 to see the bias flux.
- **Vacuum shots:** the legacy shim refuses vacuum mode, so the operator runs B0 through Conductor directly (`infrastructure.working_gas.vacuum=1`).

**Predictions** (nominal run at the median wall, then 40 Monte Carlo copies over wall state, bank voltage and random disruptions; position waveforms shaped by `gm/waveforms.py`, radial ×1.25, clipped at 16 V):

| line | what | nominal [ms] | flux limit [ms] | MC median [ms] | burn-through failures | core flux start → end [V·s] | Ip max [kA] | q min | mean U_loop [V] |
|---|---|---|---|---|---|---|---|---|---|
| B1ref | 775/320 V, delayed timing, no bias (checks that the later trigger alone changes nothing) | 61.2 | 66.5 | 61.2 | 9/40 | +0.013 → 0.198 | 7.9 | 3.9 | 3.02 |
| B1 | 775/320 V, bias 8000 counts released at breakdown, no braking | 74.5 | 76.8 | 74.4 | 0/40 | -0.088 → 0.192 | 8.6 | 3.5 | 3.77 |
| B2 | 775/320 V, bias + feed-forward brake (8000 counts from +13 ms) | 77.2 | 79.5 | 77.2 | 0/40 | -0.088 → 0.186 | 8.0 | 3.7 | 3.55 |
| B3 | 775/280 V, bias + brake (the bias release carries the breakdown) | 82.8 | 88.8 | 82.5 | 0/40 | -0.088 → 0.176 | 7.0 | 4.4 | 3.19 |
| B4 | 900/260 V, bias + brake | 93.2 | 93.7 | 92.3 | 1/40 | -0.088 → 0.175 | 7.2 | 5.3 | 2.83 |
| B5 | 1100/240 V, bias + brake | 102.8 | 103.1 | 102.4 | 1/40 | -0.088 → 0.164 | 7.4 | 5.1 | 2.45 |
| B6 | 1200/220 V, bias + brake | 108.2 | 109.3 | 107.7 | 1/40 | -0.088 → 0.150 | 7.1 | 6.1 | 2.20 |
| B7 | 1100/260 V, bias + PID SP40, Kp −2048 (needs the K1 fix) | 98.2 | 98.6 | 96.8 | 0/40 | -0.089 → 0.172 | 7.9 | 5.4 | 2.65 |

B0 (vacuum, 800/400 V, through Conductor): **B0a** without bias: the core swings 0.213 V·s.
**B0b** with the bias: the core sits at -0.101 V·s when the bank fires and swings 0.315 V·s.
Before t_cd the loop voltage reaches -4.8 V and the chamber current -494 A,
with Bt still off, so nothing can break down.

**Order and stop rules:**
- **6.0** B0a, B0b. Go on only if the raw U_loop integral shows the bias reaching ≤ −0.05 V·s and B0b's swing exceeding B0a's. If it falls short, hysteresis or remanence is eating the bias: try a slower ramp (5→30 ms) or a reversing "degauss" ramp before the bias, and stop if that fails too.
- **6.1** B1ref, B1, B1, B1ref (interleaved). Expect +10–13 ms. Watch breakdown: STOR-M saw a bias current spoil the field null at breakdown. If breakdown gets worse, release the bias earlier (finish at t_cd instead of t_cd + 4 ms).
- **6.2** B2 ×3.
- **6.3** U_cd steps down, one at a time, only while every breakdown succeeds: B3 (280 V), then 260 V, then 240 V.
- **6.4** Bt up: B4 (900 V), B5 (1100 V), B6 (1200 V, the form maximum). The model's high-Bt lengths carry the largest uncertainty: Ip on #54984 (1105 V) came out 30 % high.
- **6.5** B7, once the K1-fixed bitstream exists: PID trimming around the bias, for reproducibility rather than length.

**How sure.** The gain from pre-bias is +11 to +20 ms in every variant tried:
- effective coupling −8 … −15 turns;
- wall impurity fraction ×0.7 … ×1.4 (with ×1.4 the unbiased line fails burn-through, the biased one still reaches 85 ms);
- confinement ∝ q^1.5 instead of the fitted q^2.2.

The absolute lengths depend on that confinement law: with q^1.5 the 900 V ladder reads 54 → 70 → 82 ms instead of 72 → 86 → 103 ms.

**Command lines** (bitstream `1.3.0` does not exist yet; the operator dry-runs each line first):

```
# B1ref: 775/320 V, delayed timing, no bias (checks that the later trigger alone changes nothing)
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=775,t_Bt=34800,U_cd=320,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,1;49000,2;54000,2;59000,5;64000,10;69000,16;74000,16;79000,16;84000,16;89000,11;94000,6;99000,2;104000,0;113950,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,-1;64000,-4;69000,-8;74000,-11;79000,-11;84000,-8;89000,-5;94000,-3;99000,-1;104000,0;113950,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B1ref"
```
```
# B1: 775/320 V, bias 8000 counts released at breakdown, no braking
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=775,t_Bt=34800,U_cd=320,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,2;54000,2;59000,2;64000,4;69000,4;74000,4;79000,5;84000,10;89000,16;94000,16;99000,12;104000,6;109000,4;114000,0;123725,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,-1;84000,-4;89000,-8;94000,-8;99000,-6;104000,-3;109000,-2;114000,0;123725,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B1"
```
```
# B2: 775/320 V, bias + feed-forward brake (8000 counts from +13 ms)
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=775,t_Bt=34800,U_cd=320,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,1;54000,2;59000,2;64000,2;69000,4;74000,4;79000,4;84000,5;89000,10;94000,14;99000,12;104000,9;109000,5;114000,2;119000,0;126450,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,-1;89000,-4;94000,-7;99000,-6;104000,-4;109000,-2;114000,-1;119000,0;126450,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0;43,0;48,8000;120,8000;123,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B2"
```
```
# B3: 775/280 V, bias + brake (the bias release carries the breakdown)
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=775,t_Bt=34800,U_cd=280,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,1;54000,2;59000,2;64000,2;69000,2;74000,2;79000,2;84000,2;89000,4;94000,6;99000,9;104000,9;109000,8;114000,5;119000,2;124000,2;129000,0;135825,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,0;89000,-1;94000,-2;99000,-4;104000,-4;109000,-3;114000,-2;119000,-1;124000,-1;129000,0;135825,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0;43,0;48,8000;120,8000;123,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B3"
```
```
# B4: 900/260 V, bias + brake
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=900,t_Bt=34800,U_cd=260,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,1;54000,2;59000,2;64000,2;69000,2;74000,2;79000,2;84000,2;89000,2;94000,2;99000,4;104000,5;109000,8;114000,6;119000,5;124000,6;129000,2;134000,0;140825,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,0;89000,0;94000,0;99000,-1;104000,-2;109000,-3;114000,-3;119000,-2;124000,-3;129000,-1;134000,0;140825,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0;43,0;48,8000;120,8000;123,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B4"
```
```
# B5: 1100/240 V, bias + brake
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=1100,t_Bt=34800,U_cd=240,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,1;54000,2;59000,2;64000,2;69000,2;74000,2;79000,2;84000,2;89000,2;94000,2;99000,2;104000,2;109000,2;114000,4;119000,4;124000,8;129000,5;134000,4;139000,2;144000,0;150275,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,0;89000,0;94000,0;99000,0;104000,0;109000,-1;114000,-1;119000,-2;124000,-3;129000,-3;134000,-2;139000,-1;144000,0;150275,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0;43,0;48,8000;120,8000;123,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B5"
```
```
# B6: 1200/220 V, bias + brake
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=1200,t_Bt=34800,U_cd=220,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,1;54000,2;59000,2;64000,2;69000,2;74000,2;79000,2;84000,2;89000,2;94000,2;99000,2;104000,1;109000,1;114000,1;119000,1;124000,4;129000,4;134000,4;139000,2;144000,2;149000,0;156575,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,0;89000,0;94000,0;99000,0;104000,0;109000,0;114000,0;119000,0;124000,-1;129000,-2;134000,-2;139000,-1;144000,-1;149000,0;156575,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;130,0',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0;43,0;48,8000;120,8000;123,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B6"
```
```
# B7: 1100/260 V, bias + PID SP40, Kp −2048 (needs the K1 fix)
./Dirigent.sh --discharge --infrastructure.bt_ecd "U_Bt=1100,t_Bt=34800,U_cd=260,t_cd=35000,O_Bt='CW',O_cd='CW'" --infrastructure.workinggas "S_mode='p_wg',S_gas='H',p_H=12,U_v=0" --infrastructure.positionstabilization "main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,1;44000,1;49000,2;54000,2;59000,2;64000,2;69000,4;74000,4;79000,4;84000,2;89000,2;94000,2;99000,2;104000,4;109000,5;114000,6;119000,8;124000,8;129000,6;134000,2;139000,0;145725,0',vertical_switch='on',vertical_waveform='1000,0;4000,0;9000,0;14000,0;19000,0;24000,0;29000,0;34000,0;39000,0;44000,0;49000,0;54000,0;59000,0;64000,0;69000,0;74000,0;79000,0;84000,0;89000,0;94000,0;99000,0;104000,-1;109000,-2;114000,-3;119000,-4;124000,-3;129000,-3;134000,-1;139000,0;145725,0'" --infrastructure.currentstabilization "main_switch='off',FPGA_waveform='0,0;37.8,0;39.8,1500;42.8,3000;45.8,3400;83.8,3400',waveform_FF='0,0;3,0;25,8000;34.7,8000;39,0',PID_Kp=-2048,PID_Ki=0,PID_Kd=0,FPGA_bitstream_version='1.3.0'" --comment "PID series P6 B7"
```
