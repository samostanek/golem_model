# Analysis scripts (rounds 4–5)

These are one-off analyses behind the README and `docs/research/`. Run them from `golem_model/` with the project venv.
All scripts here run the 0D model. The 1D analyses (`fail_model.py`, `shot_trace.py`, `yield_scan.py`,
`yield_traces.py`, `paired.py`, `paired_phase.py`, `p0d.py`, `fit_1d.py`) moved with the 1D plasma to
`legacy/model_1d/analysis/` on 2026-12-02; run them from `legacy/model_1d/`. Earlier fits and validation runs are in
`results/history/`.

| Script | What it shows | Used in |
|---|---|---|
| `fail_stats.py` | failure rate against pressure, U_cd, shot rank and predecessor (shot index) | `docs/research/golem-failure-statistics.md` |
| `fail_density.py` | ne_lav and n/n_G at the Ip peak of the 26 cached short shots | design-takeaways §0b |
| `quench_q.py` | q(a) and dIp/dt at the quench, failed against long shots | design-takeaways §0b |
| `lowdens.py` | low-density check of the fast quenches | design-takeaways §0b |
| `fail_plot.py` | Ip, U_loop, ne traces of the 26 short shots (`results/history/fail_traces.png`) | design-takeaways §0b |
| `fail_shape.py` | duration, Ip and U_loop of the model's failed repeat-set copies | README round 4c |
| `circ_check.py`, `pick_check.py`, `pick_window.py` | the pickup-loop correction against the measured U_loop | README round 5 |
| `spread_diag.py` | within-Session spread of the repeat recipe's Monte Carlo against the measured repeats | README 2026-12-01/02 |
| `rank_mc.py` | paired Monte Carlo ranking of the flat-top variants | README 2026-12-01/02 |
| `legacy_mirnov.py` | the legacy limiter Mirnov coils as a radial measurement: scan, fetch, coil-health census, camera vs Mirnov (`results/legacy_mirnov_census.json`) | README 2026-12-02 (later) §1 |
| `late_ends.py` | how the repeat recipe's long shots end: measured repeats against Monte Carlo copies (end time, Ip before the end, q_nom, end reason) | README 2026-12-02 (later) §2 |
