# Simulated proposal shots (proposal.json)

Kp* used for Phases 3-5: -1024 (the stabilizing sign under the fitted AE Techron sign). AE Techron gain scale: x1.

| line | what | nominal length [ms] | nominal end | Ip max [kA] | q min | flux at end [V s] | DAC sat. [ms] | MC median [ms] | MC p90 [ms] | MC max [ms] | short (<10 ms) | most common end (MC) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REF-55094 | #55094's recipe: position + open-loop current stabilization | 59.6 | position lost (column on the limiter) | 7.06 | 3.66 | 0.1946 | 0.0 | 59.5 | 59.7 | 59.7 | 0.13 | position lost (column on the limiter) |
| REF-noCS | position only (what the PID lines start from) | 59.8 | position lost (column on the limiter) | 7.92 | 3.69 | 0.1973 | 0.0 | 59.8 | 59.9 | 59.9 | 0.08 | position lost (column on the limiter) |
| P0 | PID loaded, gains 0 | 59.8 | position lost (column on the limiter) | 7.92 | 3.69 | 0.1973 | 0.0 | 59.8 | 59.9 | 59.9 | 0.08 | position lost (column on the limiter) |
| P1 Kp=-256 | sign test | 59.8 | position lost (column on the limiter) | 7.86 | 3.79 | 0.1974 | 0.0 | 59.8 | 59.8 | 59.9 | 0.13 | position lost (column on the limiter) |
| P1 Kp=+256 | sign test | 59.8 | position lost (column on the limiter) | 7.98 | 3.58 | 0.1972 | 0.0 | 59.8 | 59.9 | 59.9 | 0.15 | position lost (column on the limiter) |
| P2 Kp=-512 | gain ladder | 59.8 | position lost (column on the limiter) | 7.8 | 3.9 | 0.1975 | 0.0 | 59.8 | 59.8 | 59.9 | 0.1 | position lost (column on the limiter) |
| P2 Kp=+512 | gain ladder | 59.8 | position lost (column on the limiter) | 8.02 | 3.49 | 0.1971 | 0.0 | 59.8 | 59.9 | 59.9 | 0.13 | position lost (column on the limiter) |
| P2 Kp=-1024 | gain ladder | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1976 | 0.0 | 59.8 | 59.8 | 59.9 | 0.18 | position lost (column on the limiter) |
| P2 Kp=+1024 | gain ladder | 59.8 | position lost (column on the limiter) | 8.08 | 3.35 | 0.1966 | 0.0 | 59.8 | 59.9 | 59.9 | 0.13 | position lost (column on the limiter) |
| P2 Kp=-2048 | gain ladder | 59.8 | position lost (column on the limiter) | 7.47 | 4.26 | 0.1977 | 0.0 | 59.7 | 59.8 | 59.8 | 0.12 | position lost (column on the limiter) |
| P2 Kp=+2048 | gain ladder | 59.8 | position lost (column on the limiter) | 8.41 | 2.83 | 0.1961 | 9.4 | 59.8 | 59.9 | 59.9 | 0.1 | position lost (column on the limiter) |
| P3 SP50 | flat-top level, Kp*=-1024 | 59.7 | position lost (column on the limiter) | 7.34 | 4.24 | 0.1967 | 4.5 | 59.6 | 59.7 | 59.8 | 0.15 | position lost (column on the limiter) |
| P3 SP60 | flat-top level, Kp*=-1024 | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1976 | 0.0 | 59.8 | 59.8 | 59.9 | 0.18 | position lost (column on the limiter) |
| P3 SP70 | flat-top level, Kp*=-1024 | 59.9 | position lost (column on the limiter) | 8.03 | 3.51 | 0.1983 | 0.0 | 59.9 | 59.9 | 60.0 | 0.17 | position lost (column on the limiter) |
| P4 SP60d | late decline | 59.8 | position lost (column on the limiter) | 7.68 | 4.21 | 0.1975 | 0.0 | 59.8 | 59.8 | 59.9 | 0.12 | position lost (column on the limiter) |
| P5a SP60 1.2.0 | 75 ms window, Phase-3 winner | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1995 | 0.0 | 59.6 | 59.8 | 59.8 | 0.18 | position lost (column on the limiter) |
| P5 SP60x | 75 ms window | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1995 | 0.0 | 59.6 | 59.8 | 59.8 | 0.18 | position lost (column on the limiter) |
| P5 SPq30 | 75 ms window | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1994 | 0.0 | 59.7 | 59.8 | 59.8 | 0.18 | position lost (column on the limiter) |
| P5 SPq35 | 75 ms window | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1991 | 0.0 | 59.7 | 59.8 | 59.8 | 0.18 | position lost (column on the limiter) |
| P5 SPq40 | 75 ms window | 59.8 | position lost (column on the limiter) | 7.68 | 4.11 | 0.1986 | 0.0 | 59.7 | 59.8 | 59.8 | 0.2 | position lost (column on the limiter) |
| P5d SPq35+POSx | scaled, extended position waveforms | 54.7 | position lost (column on the limiter) | 7.68 | 2.92 | 0.1942 | 0.0 | 53.8 | 56.6 | 59.1 | 0.3 | position lost (column on the limiter) |
| P5e 850/320 | bank scan | 71.4 | current decayed (flux or voltage exhausted) | 8.03 | 4.26 | 0.202 | 0.0 | 71.4 | 71.8 | 73.7 | 0.07 | current decayed (flux or voltage exhausted) |
| P5e 900/320 | bank scan | 71.5 | current decayed (flux or voltage exhausted) | 8.23 | 4.27 | 0.1997 | 0.0 | 71.5 | 75.6 | 77.4 | 0.23 | current decayed (flux or voltage exhausted) |
| P5e 775/300 | bank scan | 56.3 | position lost (column on the limiter) | 7.4 | 3.01 | 0.1928 | 0.0 | 56.1 | 59.0 | 71.4 | 0.22 | position lost (column on the limiter) |
| P5e 775/340 | bank scan | 53.4 | position lost (column on the limiter) | 7.96 | 2.91 | 0.1959 | 0.0 | 53.2 | 55.7 | 56.5 | 0.1 | position lost (column on the limiter) |
| W1 REF-55094+POSx | #55094 recipe with extended position waveforms | 56.8 | position lost (column on the limiter) | 7.06 | 2.93 | 0.1914 | 0.0 | 56.4 | 69.7 | 71.1 | 0.13 | position lost (column on the limiter) |
| W2 open-loop CS to 85 ms | open-loop waveform held longer | 55.3 | position lost (column on the limiter) | 7.06 | 3.0 | 0.1884 | 0.0 | 55.1 | 56.4 | 59.8 | 0.12 | position lost (column on the limiter) |
