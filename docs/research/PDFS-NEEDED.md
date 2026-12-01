# Papers the research agents could not open (2026-12-01)

Merged from the four notes in this folder. The agents did not get around any paywall. Put downloaded PDFs in
`docs/research/pdfs/`, named by first author and year (e.g. `Kim2012_DYON.pdf`). Equations will be read from rendered
page images, not from extracted text.

Column "Notes" says which note asked for each paper: B = burnthrough-startup, T = transport-codes-numerics,
S = small-tokamaks, A = atomic-radiation-data.

## Priority 1: decide the start-up and failure model

| # | Reference | DOI / URL | Notes | Why |
|---|---|---|---|---|
| 1 | Kim, Fundamenski, Sips, "Enhancement of plasma burn-through simulation and validation in JET", Nucl. Fusion 52 (2012) 103016 | 10.1088/0029-5515/52/10/103016 | B S A | DYON equations: open-field-line confinement, neutral and impurity balances, volumes |
| 2 | H.-T. Kim, PhD thesis, Imperial College London (2013) | 10.25560/18082 (Spiral, may be open) | B | Full DYON derivation and parameter choices |
| 3 | Lloyd et al., "Low voltage ohmic and electron cyclotron heating assisted startup in DIII-D", Nucl. Fusion 31 (1991) 2031 | 10.1088/0029-5515/31/11/001 | B S | Breakdown and burn-through criteria with stray field |
| 4 | Carolan & Piotrowicz, Plasma Phys. 25 (1983) 1065 | 10.1088/0032-1028/25/10/001 | B A | Non-coronal radiation versus n_e·τ |
| 5 | de Vries et al., Nucl. Fusion 53 (2013) 053003 | 10.1088/0029-5515/53/5/053003 | S (B cites it as DV13) | JET failed start-ups: 85 % at burn-through, deconditioning |
| 6 | Stöckel et al., J. Fusion Energy 38 (2019) 253 | 10.1007/s10894-019-00215-7 | S | GOLEM machine and operation paper |
| 7 | Romero et al., Nucl. Fusion 50 (2010) 115002 | 10.1088/0029-5515/50/11/115002 | T | Energy-consistent plasma-circuit coupling (checked only from the arXiv text) |
| 8 | Mavrin, J. Fusion Energy 36 (2017) 161 | 10.1007/s10894-017-0136-z | A | Non-coronal L_z fits: validity range and definition of τ |

## Priority 2: refine models and priors

| # | Reference | DOI / URL | Notes | Why |
|---|---|---|---|---|
| 9 | Valovič, Nucl. Fusion 27 (1987) 599 | — | B S | Small-tokamak start-up |
| 10 | Raicu, Czech. J. Phys. 37 (1987) 850; Prinzler, Czech. J. Phys. 34 (1984) 665 | — | S | Start-up studies on TM-1-MH, the predecessor of GOLEM |
| 11 | Lloyd, Carolan, Warrick, PPCF 38 (1996) 1627 | 10.1088/0741-3335/38/9/012 (verify) | B | Burn-through with impurities |
| 12 | Kim et al., Nucl. Fusion 60 (2020) 126049; Kim et al., NF 64 (2024) 126010; Chen et al., NF 65 (2025) 076043 | 10.1088/1741-4326/abb95c (2020) | B | Electromagnetic DYON, plasma volume evolution |
| 13 | Gribov et al., Nucl. Fusion 47 (2007) S385; de Vries & Gribov, NF 59 (2019) 096043; Granucci et al., NF 55 (2015) 093025 | 10.1088/0029-5515/47/6/S08; 10.1088/1741-4326/ab2ef4; 10.1088/0029-5515/55/9/093025 | B | ITER start-up criteria |
| 14 | Sarancha et al., VANT 44(4) (2021) 92 | 10.21517/0202-3822-2021-44-4-92-110 | S | The PDF link returned a web page |
| 15 | GOLEM EPS education papers 2024–2025 | lac913.epfl.ch (blocks automated access) | S | Recent GOLEM measurements |
| 16 | ISTTOK, EPS 2000, paper p4_035 | — | S | 0D model of ISTTOK with fitted Z_eff |
| 17 | Grover, FED 112 (2016) 1038; Svoboda, FED 86 (2011) 1310; Markovič, FED 2013 and 2015 (iron-core models) | — | S | GOLEM engineering, transformer and core |
| 18 | GOLEM theses on the GOLEM wiki: Kocman, Markovič, Veverka, Leitl, Matěna, Mácha, Kubincová | golem.fjfi.cvut.cz wiki (probably open; not tried) | S | Measurements and models of GOLEM |

## Priority 3: numerics and data cross-checks

| # | Reference | DOI / URL | Notes | Why |
|---|---|---|---|---|
| 19 | Felici & Sauter, PPCF 54 (2012) 025002 | 10.1088/0741-3335/54/2/025002 | T | RAPTOR numerics |
| 20 | ASTRA manual, IPP report 5/98 (clean scan) | — | T | Circuit boundary condition, Eqs. (72)–(74); only an OCR copy was read |
| 21 | Hirshman, Hawryluk, Birge, NF 17 (1977) 611; Ejima et al., NF 22 (1982) 1313 | 10.1088/0029-5515/17/3/016; 10.1088/0029-5515/22/10/006 | T | Conductivity fit; resistive voltage from flux |
| 22 | Erba et al., PPCF 39 (1997) 261 | — | T | JET Bohm/gyro-Bohm χ coefficients |
| 23 | Dnestrovskij et al., Plasma Phys. Rep. 28 (2002); Kasyanova et al. (2024) | 10.1134/1.1520282; 10.1134/S1063780X24600208 | T | Canonical-profile χ |
| 24 | Summers et al., PPCF 48 (2006) 263; Post et al., ADNDT 20 (1977) 397; Pütterich et al., NF 59 (2019) 056013 | 10.1088/0741-3335/48/2/007 | A | ADAS method; radiation-coefficient cross-checks |
