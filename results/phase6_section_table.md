| line | what | nominal [ms] | ends by | position held [ms] | MC median [ms] | start failures | core flux start → end [V·s] | Ip max [kA] | q min | mean U_loop [V] |
|---|---|---|---|---|---|---|---|---|---|---|
| B1ref | 775/320 V, delayed timing, no bias (checks that the later trigger alone changes nothing) | 50.2 | quench as the core saturates (flux exhausted) | 50.2 | 48.9 | 9/40 | +0.013 → 0.180 | 9.45 | 3.09 | 3.33 |
| B1 | 775/320 V, bias 8000 counts released at breakdown, no braking | 52.1 | q(a) < 2.0 | 65.0 | 51.0 | 10/40 | -0.072 → 0.117 | 10.92 | 2.0 | 3.62 |
| B2 | 775/320 V, bias + feed-forward brake (8000 counts from +13 ms) | 55.8 | q(a) < 2.0 | 84.0 | 54.8 | 6/40 | -0.072 → 0.121 | 9.9 | 2.0 | 3.46 |
| B3 | 775/280 V, bias + brake (the bias release carries the breakdown) | 60.6 | q(a) < 2.0 | 86.9 | 59.7 | 8/40 | -0.072 → 0.122 | 8.17 | 2.0 | 3.19 |
| B4 | 900/260 V, bias + brake | 68.8 | q(a) < 2.0 | 92.7 | 67.7 | 6/40 | -0.072 → 0.131 | 7.56 | 2.0 | 2.95 |
| B5 | 1100/240 V, bias + brake | 78.1 | q(a) < 2.0 | 99.6 | 75.6 | 10/40 | -0.072 → 0.137 | 7.01 | 2.0 | 2.68 |
| B6 | 1200/220 V, bias + brake | 83.0 | q(a) < 2.0 | 102.5 | 81.1 | 10/40 | -0.072 → 0.135 | 6.33 | 2.0 | 2.5 |
| B7 | 1100/260 V, bias + PID SP40, Kp −2048 (needs the K1 fix) | 65.9 | q(a) < 2.0 | 86.2 | 63.7 | 11/40 | -0.050 → 0.140 | 7.41 | 2.0 | 2.88 |

B0 (vacuum, 800/400 V): **B0a** without bias swings the core 0.209 V·s. **B0b** with the bias sits at -0.085 V·s when the bank fires and swings 0.293 V·s; before t_cd the loop voltage reaches -4.0 V and the chamber current -412 A, with Bt off.
