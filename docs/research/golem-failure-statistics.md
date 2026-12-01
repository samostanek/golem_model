# GOLEM discharge failures in the Conductor era: what the shot index shows (2026-12-01)

Computed from `data/conductor_index.json` (read-only HTTP data fetched earlier). Script:
`analysis/fail_stats.py`.

**Shots used:** the 497 usable shots of `calibrate.bd_usable` (completed, H2, primary connected, U_cd ≥ 150 V,
p ≥ 3 mPa, U_bt ≥ 300 V).

**Failure:** either "no breakdown" (b_plasma = 0, 55 shots) or "short" (plasma for < 10 ms, 108 shots); 163 in total
(33 %). The "short" class is mostly burn-through failure. It may also contain early losses of position and
runaway-dominated shots; the index cannot tell these apart.

## Single-variable tables (fail % / no breakdown % / short %)

| Measured pre-discharge pressure [mPa] | n | fail | no bd | short |
|---|---|---|---|---|
| < 8 | 28 | 61 | 14 | 46 |
| 8–9 | 16 | 50 | 13 | 38 |
| 9–10 | 235 | 39 | 9 | 30 |
| 10–11 | 42 | 31 | 14 | 17 |
| 11–12 | 94 | 15 | 5 | 10 |
| 12–13 | 9 | 22 | 11 | 11 |
| 13–15 | 22 | 27 | 27 | 0 |
| ≥ 15 | 48 | 21 | 19 | 2 |

| U_cd reached [V] | n | fail | no bd | short |
|---|---|---|---|---|
| < 285 | 14 | 100 | 93 | 7 |
| 285–300 | 13 | 62 | 54 | 8 |
| 300–340 | 96 | 17 | 8 | 8 |
| 340–390 | 82 | 27 | 10 | 17 |
| 390–470 | 232 | 36 | 6 | 31 |
| ≥ 470 | 60 | 32 | 10 | 22 |

| Shot number within the Session | n | fail | no bd | short |
|---|---|---|---|---|
| 1st | 41 | 51 | 2 | 49 |
| 2nd–3rd | 62 | 40 | 8 | 32 |
| 4th–6th | 63 | 30 | 11 | 19 |
| 7th–10th | 65 | 26 | 11 | 15 |
| 11th– | 266 | 30 | 13 | 17 |

**Persistence:** a shot whose predecessor in the same Session failed fails 43 % of the time (29 % short), against
25 % (15 % short) when the predecessor burnt through.

**E_t delay after the Bt trigger:** 0.15–0.25 ms (331 shots), 30 % fail. 1–10 ms (103 shots), 43 % fail, of which
28 % do not break down.

**U_bt:** 600–700 V gives 55 % failures; 760 V and above gives 31–33 %.

**Time since the previous shot:** no clear trend (20–35 %).

## Logistic regression (burn-through regime)

Shots with U_cd ≥ 285 V, p_req ≥ 9 mPa and no probe head: n = 378, 29 % fail. Coefficients are per standard
deviation of each variable. A weak ridge prior is applied; ± is the BFGS approximation of the standard error.

| Variable | Coefficient | z |
|---|---|---|
| Measured pressure | −0.15 ± 0.15 | −1.1 |
| U_cd | +0.24 ± 0.14 | +1.7 |
| U_bt | −0.36 ± 0.14 | −2.6 |
| E_t delay | +0.92 ± 0.32 | +2.9 |
| Previous shot failed | +0.39 ± 0.11 | +3.5 |
| Shot number in the Session | −0.09 ± 0.15 | −0.6 |
| log(minutes since previous shot) | +0.06 ± 0.13 | +0.5 |

The variables are confounded with the Session: each Session ran its own recipe, pressure and U_cd. Read the
coefficients as directions, not effect sizes.

## What this means for the model

1. **Wall conditioning by discharges is the strongest visible effect.** Half of the first shots of a Session fail,
   almost all of them "short" (burn-through, not breakdown). The rate falls to about 15–20 % after 5–10 shots. Failures
   also persist from shot to shot. This is the wall-state behaviour DYON and the JET data describe: an impurity
   (O/C/H2O) inventory that discharges clean off. A per-Session constant cannot reproduce it.
   - **Model:** the impurity content, or the initial O inventory, decays with the shot number in the Session,
     I_k = I_∞ + (I_0 − I_∞) exp(−k/k_c), with k_c ≈ 3–5 shots from the table. It is raised again after a failed shot.
2. **Pressure.** Below 9–10 mPa, short failures rise steeply: 30–46 % at < 10 mPa against about 10 % at 11–12 mPa.
   That is consistent with burn-through, where less gas means a higher impurity-to-hydrogen ratio. Above 13 mPa the
   failures become no-breakdown ones, consistent with Paschen and Townsend (higher p needs more E).
3. **U_cd.** No-breakdown below 300 V, which is the Townsend threshold. Above 390 V there are *more* short failures
   (31 %). The cause may be confounding with the early-November Sessions that ran high U_cd, or a real effect: a faster
   current rise, an earlier q(a) < 2, runaways, or position. Check it in the model, not as a prior.
4. **E_t delay.** Long delays (1–10 ms after the Bt trigger) fail more often, and by no breakdown. This fits stray fields
   from the iron core or the vessel changing with the delay, and so the connection length (Lloyd, DYON). Short delays
   (< 0.15 ms) also fail, from too little B_t.
5. **U_bt.** More B_t means fewer failures, consistent with L_f ∝ B_t/B_⊥.
