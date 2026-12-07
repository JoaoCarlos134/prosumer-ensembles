# Preliminary look: the first 17 issues (18/11-04/12/2026) against ERA5

**NOT the P3 test.** P3 (ensemble mean as the forecast for days 4-15, members as the band) needs 2-3 months of
issues and a gate written before it runs. This is a first look only: 17 issues, 2 sites, one late-spring spell,
strongly correlated pairs, and no significance test on purpose.

    python analise_preliminar.py ../dados/ensembles resultados_preliminares

Truth = ERA5 daily GHI from the Open-Meteo archive (a reanalysis, not a pyranometer; available to 06/12 when this
ran). Unit: daily GHI total, kWh/m²/day, local day (America/Sao_Paulo); mean observed 4.74. Lead 1 = the day after
the night of collection. Outputs in `resultados_preliminares/` (`resumo_por_lead.txt` is the full table).

Ensemble-mean MAE (kWh/m²/day) and coverage of the 10-90% member band (80% if well calibrated):

| Model | Lead 1-3 | 4-7 | 8-10 | 11-15 | Band coverage at 4-7 |
|---|---|---|---|---|---|
| ECMWF AIFS | **0.70** | **0.89** | **1.11** | 1.49 | 74% |
| ECMWF IFS | 0.80 | 0.94 | 1.24 | **1.43** | 85% |
| NCEP GEFS | 1.03 | 0.97 | 1.35 | – | 94% |
| GEM | 1.40 | 1.35 | 1.28 | 1.56 | 72% |
| ICON-EPS | 2.01 | 1.88 | – | – | 30% |
| Multi-model mean | 0.97 | 1.03 | 1.17 | 1.47 | – |

What it suggests (to be confirmed with months of data, not concluded):

1. The ensemble mean beats the control member at every lead for every model, most at days 4+ (AIFS −30%,
   GEFS −37%, GEM −16% MAE at 4-7). This is the direction P3 expects.
2. ECMWF (AIFS, then IFS) is the best single source; the AIFS bands are a bit narrow (71-74% at 1-7 days).
3. **ICON-EPS is suspect**: biased −2 kWh/m²/day (about −40%) with 16-30% band coverage. That looks like a
   variable or processing problem in how its GHI comes through Open-Meteo, not just a bad model. Check it before
   P3; until then it drags the multi-model mean down (which is why the multi-model mean loses to AIFS alone).
4. All models drift positive (too sunny) at 8-15 days, the usual slide toward climatology.
