# Preliminary look: the issues collected so far against ERA5

**NOT the P3 test.** P3 (ensemble mean as the forecast for days 4-15, members as the band) needs 2-3 months of
issues and a gate written before it runs. This is a first look only: few issues, 2 sites, one late-spring spell,
strongly correlated pairs, and no significance test on purpose.

    python analise_preliminar.py ../dados/ensembles resultados_preliminares

**Truth** = ERA5 daily GHI from the Open-Meteo archive, asked for explicitly with `models=era5`. ERA5 is a
reanalysis on a 0.25° grid, not a pyranometer, and it arrives 5-7 days late, so on 2026-12-07 it covered
19/11-30/11 only. **Issues scored**: only the on-time ones (collected 02:00-03:59 UTC), 15 of them (19/11-03/12).
The three late files (18/11 12:05, 04/12 12:31, 07/12 12:49 UTC) are left out: a late file can hold newer model
cycles and its local date shifts every lead, so it is a different issue from the 23:30-local one. Unit: daily GHI
total, kWh/m²/day, local day (America/Sao_Paulo); mean observed 3.70. Lead 1 = the day after the night of
collection. The full table is `resultados_preliminares/resumo_por_lead.txt`.

## Correction of 2026-12-07: the first version scored the forecasts against IFS, not ERA5

The first version of this analysis (in the cluster's zip and in this repo's first commit) did not pass
`models=era5`. The archive then answers with its "best_match", which for these recent days is the **ECMWF IFS
forecast** (checked: every saved "truth" value equals `models=ecmwf_ifs`; e.g. Curitiba 28/11: 3.02 kWh/m² for
both, ERA5 0.63). So it scored the forecasts partly against one of themselves, which favoured IFS and AIFS, and
its conclusions are **withdrawn**: "ECMWF (AIFS, then IFS) is the best single source" and "ICON-EPS is biased
−40%, probably a processing problem". Found by an independent review the same day.

## What the corrected look shows (19/11-30/11, 15 on-time issues)

Ensemble-mean MAE (kWh/m²/day), mean bias, and coverage of the 10-90% member band (80% if well calibrated):

| Model | MAE lead 1-3 | MAE 4-7 | Bias 1-3 | Bias 4-7 | Band coverage 1-3 / 4-7 |
|---|---|---|---|---|---|
| ECMWF AIFS | 1.12 | 1.50 | +0.94 | +1.28 | 52% / 50% |
| ECMWF IFS | 1.12 | 1.55 | +0.76 | +1.20 | 59% / 53% |
| GEM | 1.06 | 1.56 | +0.08 | +0.58 | 65% / 53% |
| ICON-EPS | 1.21 | **1.24** | −0.77 | −0.47 | 52% / 56% |
| NCEP GEFS | 1.27 | 1.65 | +1.08 | +1.31 | 62% / 73% |
| Multi-model mean | **0.92** | 1.44 | | | |

Leads 8-15 have 2-5 issues and 6-24 pairs each: see the txt, read nothing into them.

What it suggests (to be confirmed with months of data, not concluded):

1. **The reference decides the ranking.** Against the IFS "truth" ECMWF looked best and ICON-EPS worst; against
   ERA5 every model is within ~0.2 kWh/m²/day at leads 1-3 and ICON-EPS is the best single model at 4-7. Over the
   same 24 site-days the IFS "truth" is 1.05 kWh/m²/day sunnier than ERA5 on average (1.37 in absolute
   terms). ERA5 is a model too, so neither is ground truth: P3 should be scored on measured irradiance or generation.
2. Every model but ICON-EPS is too sunny against ERA5 (+0.8 to +1.3 kWh/m²/day for ECMWF and GEFS); ICON-EPS
   is too cloudy (−0.5 to −0.8). The multi-model mean partly cancels the two, which may be why it has the lowest
   MAE at leads 1-3.
3. The member bands are too narrow against ERA5 (50-73% coverage instead of 80%), part of which is the bias.
4. The ensemble mean beats the control member in most cells (14 of 17), not all: IFS at 4-7 and AIFS at 8-15 are
   the exceptions.
