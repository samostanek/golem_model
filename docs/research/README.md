# Research notes for the GOLEM model design (round 4c, 2026-12-01)

Literature, paper and code surveys made by research agents to guide the 1D plasma model (`gm/plasma1d.py`) and its
start-up phase (the 1D plasma is legacy since 2026-12-02: `golem_model/legacy/model_1d/`; the model is now 0D only).
Each file names its sources (DOI or URL). Equations taken from text extraction are marked
"(from text, verify)"; equations checked against a rendered page or a code implementation say so.

| File | Topic |
|---|---|
| `burnthrough-startup.md` | Burn-through and start-up models (DYON, SCENPLINT, BKD0, Lloyd criteria): failure physics, neutrals, impurities, volume vs profile |
| `transport-codes-numerics.md` | 1D transport codes (TORAX, RAPTOR, ASTRA, JETTO, ...): current diffusion, circuit coupling, boundary conditions, ohmic transport models, neoclassical resistivity |
| `small-tokamaks.md` | Small ohmic tokamaks (GOLEM, CASTOR, ISTTOK, COMPASS, TCABR, ...): measured profiles, edge, Zeff, ramp-up, runaways, existing models of GOLEM |
| `atomic-radiation-data.md` | Impurity radiation and ionization data for 1-100 eV (ADAS/OpenADAS, aurora, non-coronal effects) and how to use them |
| `golem-failure-statistics.md` | Empirical failure rates from the Conductor shot index (pressure, U_cd, shot number in the Session, persistence, delay) |
| `design-takeaways.md` | Synthesis: what the four notes change in the model, and in what order |
| `PDFS-NEEDED.md` | Papers the agents could not open, for the user to download (put them in `pdfs/`) |
