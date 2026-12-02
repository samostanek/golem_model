# Simulated proposal shots (proposal.json)

Kp* used for Phases 3-5: -1024 (the stabilizing sign under the fitted AE Techron sign). AE Techron gain scale: x1.

| line | what | nominal length [ms] | nominal end | Ip max [kA] | q min | flux at end [V s] | DAC sat. [ms] | MC median [ms] | MC p90 [ms] | MC max [ms] | short (<10 ms) | most common end (MC) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REF-55094 | #55094's recipe: position + open-loop current stabilization | 53.4 | quench as the core saturates (flux exhausted) | 7.34 | 3.11 | 0.1788 | 0.0 | 49.8 | 56.6 | 61.1 | 0.18 | quench as the core saturates (flux exhausted) |
| REF-noCS | position only (what the PID lines start from) | 50.2 | quench as the core saturates (flux exhausted) | 9.45 | 3.12 | 0.1808 | 0.0 | 47.3 | 55.2 | 61.2 | 0.2 | quench as the core saturates (flux exhausted) |
| P0 | PID loaded, gains 0 | 50.2 | quench as the core saturates (flux exhausted) | 9.45 | 3.12 | 0.1805 | 0.0 | 47.3 | 55.2 | 61.2 | 0.2 | quench as the core saturates (flux exhausted) |
| P1 Kp=-256 | sign test | 50.1 | quench as the core saturates (flux exhausted) | 9.33 | 3.15 | 0.1805 | 0.0 | 46.5 | 54.1 | 62.7 | 0.18 | quench as the core saturates (flux exhausted) |
| P1 Kp=+256 | sign test | 50.3 | quench as the core saturates (flux exhausted) | 9.57 | 3.03 | 0.1805 | 0.0 | 49.9 | 57.9 | 60.6 | 0.2 | quench as the core saturates (flux exhausted) |
| P2 Kp=-512 | gain ladder | 50.1 | quench as the core saturates (flux exhausted) | 9.22 | 3.12 | 0.1805 | 0.0 | 49.8 | 55.1 | 59.2 | 0.15 | quench as the core saturates (flux exhausted) |
| P2 Kp=+512 | gain ladder | 50.4 | quench as the core saturates (flux exhausted) | 9.67 | 2.94 | 0.1805 | 0.0 | 47.1 | 54.7 | 59.2 | 0.18 | quench as the core saturates (flux exhausted) |
| P2 Kp=-1024 | gain ladder | 50.0 | quench as the core saturates (flux exhausted) | 9.0 | 3.04 | 0.1805 | 0.0 | 46.6 | 55.1 | 58.5 | 0.25 | quench as the core saturates (flux exhausted) |
| P2 Kp=+1024 | gain ladder | 50.8 | quench as the core saturates (flux exhausted) | 9.83 | 2.78 | 0.1805 | 0.0 | 48.4 | 55.1 | 61.4 | 0.18 | quench as the core saturates (flux exhausted) |
| P2 Kp=-2048 | gain ladder | 50.1 | quench as the core saturates (flux exhausted) | 8.64 | 2.95 | 0.1806 | 8.9 | 48.2 | 54.9 | 62.8 | 0.18 | quench as the core saturates (flux exhausted) |
| P2 Kp=+2048 | gain ladder | 51.0 | quench as the core saturates (flux exhausted) | 10.71 | 2.6 | 0.1804 | 17.6 | 49.3 | 54.3 | 57.8 | 0.15 | quench as the core saturates (flux exhausted) |
| P3 SP50 | flat-top level, Kp*=-1024 | 50.6 | quench as the core saturates (flux exhausted) | 8.55 | 2.93 | 0.1806 | 9.5 | 47.9 | 54.7 | 58.8 | 0.18 | quench as the core saturates (flux exhausted) |
| P3 SP60 | flat-top level, Kp*=-1024 | 50.0 | quench as the core saturates (flux exhausted) | 9.0 | 3.04 | 0.1805 | 0.0 | 46.6 | 55.1 | 58.5 | 0.25 | quench as the core saturates (flux exhausted) |
| P3 SP70 | flat-top level, Kp*=-1024 | 49.5 | quench as the core saturates (flux exhausted) | 9.47 | 3.22 | 0.1805 | 0.0 | 49.5 | 56.2 | 60.0 | 0.15 | quench as the core saturates (flux exhausted) |
| P4 SP60d | late decline | 50.1 | quench as the core saturates (flux exhausted) | 8.98 | 2.99 | 0.1806 | 0.8 | 47.5 | 56.5 | 61.1 | 0.23 | quench as the core saturates (flux exhausted) |
| P5a SP60 1.2.0 | 75 ms window, Phase-3 winner | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.34 | 0.1798 | 0.0 | 50.0 | 57.2 | 60.1 | 0.18 | quench as the core saturates (flux exhausted) |
| P5 SP60x | 75 ms window | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.34 | 0.1798 | 0.0 | 50.0 | 57.2 | 60.1 | 0.18 | quench as the core saturates (flux exhausted) |
| P5 SPq30 | 75 ms window | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.34 | 0.1798 | 0.0 | 50.8 | 56.5 | 61.4 | 0.18 | quench as the core saturates (flux exhausted) |
| P5 SPq35 | 75 ms window | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.34 | 0.1798 | 0.0 | 49.4 | 58.5 | 64.1 | 0.23 | quench as the core saturates (flux exhausted) |
| P5 SPq40 | 75 ms window | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.34 | 0.1797 | 0.0 | 48.6 | 55.5 | 63.1 | 0.2 | quench as the core saturates (flux exhausted) |
| P5d SPq35+POSx | scaled, extended position waveforms | 50.5 | quench as the core saturates (flux exhausted) | 9.0 | 3.09 | 0.1798 | 0.0 | 49.5 | 57.4 | 66.0 | 0.18 | quench as the core saturates (flux exhausted) |
| P5e 850/320 | bank scan | 51.5 | quench as the core saturates (flux exhausted) | 9.1 | 3.28 | 0.1797 | 0.0 | 49.9 | 60.3 | 69.5 | 0.15 | quench as the core saturates (flux exhausted) |
| P5e 900/320 | bank scan | 52.1 | quench as the core saturates (flux exhausted) | 9.16 | 3.42 | 0.1797 | 0.0 | 51.1 | 59.5 | 74.0 | 0.27 | quench as the core saturates (flux exhausted) |
| P5e 775/300 | bank scan | 51.5 | quench as the core saturates (flux exhausted) | 8.53 | 2.84 | 0.1793 | 0.0 | 50.2 | 61.2 | 71.6 | 0.18 | quench as the core saturates (flux exhausted) |
| P5e 775/340 | bank scan | 49.5 | quench as the core saturates (flux exhausted) | 9.48 | 3.14 | 0.1804 | 9.4 | 45.6 | 60.0 | 64.6 | 0.15 | quench as the core saturates (flux exhausted) |
| W1 REF-55094+POSx | #55094 recipe with extended position waveforms | 53.4 | quench as the core saturates (flux exhausted) | 7.34 | 2.36 | 0.1788 | 0.0 | 51.7 | 60.2 | 65.4 | 0.15 | quench as the core saturates (flux exhausted) |
| W2 open-loop CS to 85 ms | open-loop waveform held longer | 53.5 | quench as the core saturates (flux exhausted) | 7.34 | 2.38 | 0.1786 | 0.0 | 51.2 | 62.1 | 71.3 | 0.23 | quench as the core saturates (flux exhausted) |
