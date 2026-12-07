# prosumer-ensembles: Open-Meteo ensemble forecasts as issued, collected daily

[![coleta](https://github.com/JoaoCarlos134/prosumer-ensembles/actions/workflows/coleta.yml/badge.svg)](https://github.com/JoaoCarlos134/prosumer-ensembles/actions/workflows/coleta.yml)
[![verifica](https://github.com/JoaoCarlos134/prosumer-ensembles/actions/workflows/verifica.yml/badge.svg)](https://github.com/JoaoCarlos134/prosumer-ensembles/actions/workflows/verifica.yml)

**Status:** <!-- status -->last file `ens_2026-12-07.parquet`, 148,992 rows, collected 2026-12-07 12:50 UTC<!-- /status -->
(updated by each run; the full log is [`dados/STATUS.log`](dados/STATUS.log)).

Every night at 02:30 UTC, this repository saves the hourly solar irradiance (GHI) and 2 m temperature forecasts of
five weather ensembles, **every member**, for the next 16 days at two sites in Paraná, Brazil. It exists because
Open-Meteo deletes ensemble members after 3 days and keeps no archive of past ensemble runs: a day that is not
collected is lost for good.

The data feed test P3 of [`prosumer`](https://github.com/JoaoCarlos134/prosumer) (a library for day-ahead PV
generation and household consumption forecasting): is the ensemble mean a better forecast for days 4-15, and do the
members give an honest range? That test needs 2-3 months of issues.

## What is here

| Path | What |
|---|---|
| `dados/ensembles/ens_YYYY-MM-DD.parquet` | One issue per day (the UTC date of the collection in the name). |
| `dados/STATUS.log` | One line per run: rows and members per model, or the failure. The lines before 2026-12-07 come from the cluster. |
| `scripts/10_coleta_ensembles.py` | The collector (same file as `experimentos/testes_previsao/scripts/10_coleta_ensembles.py` in `prosumer`). |
| `scripts/status_readme.py` | Rewrites the status line above after each run. |
| `analise/` | A preliminary look at the first 17 issues against ERA5 ([`analise/README.md`](analise/README.md)). Not the P3 test. |
| `.github/workflows/` | `coleta.yml` (the collection), `verifica.yml` (the missing-day alert). |

### File format

Long format, one row per site, model, member and hour:

| Column | Meaning |
|---|---|
| `sitio` | `Cascavel` (-24.83, -53.65) or `Curitiba` (-25.4284, -49.2733): rounded, public coordinates (city level). |
| `modelo` | `ecmwf_ifs025_ensemble` (51 members), `ecmwf_aifs025_ensemble` (51), `ncep_gefs025` (31), `icon_seamless_eps` (40), `gem_global_ensemble` (21). |
| `membro` | Member number; 0 = control. |
| `ds` | Valid time, UTC, hourly. |
| `ghi` | Global horizontal irradiance, W/m², mean over the hour ending at `ds`. |
| `temp` | 2 m temperature, °C. |
| `coletado_utc` | When the forecast was downloaded (one value per file). |

148,992 rows per file. **An empty `ghi` past each model's horizon is expected** (ICON-EPS ~7 days, GEFS ~10, IFS
and AIFS ~15, GEM 16; about 19% of the rows).

```python
import glob, pandas as pd
x = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob("dados/ensembles/ens_*.parquet")))
mean = x.groupby(["coletado_utc", "sitio", "modelo", "ds"]).ghi.mean()   # ensemble mean per issue
```

## How it runs

- `coleta.yml` runs at **02:30 UTC** (23:30 in Brazil, the time the series was built on) and again at **06:17 UTC**
  as a safety net; it can also be started by hand (Actions > coleta > Run workflow, or
  `gh workflow run coleta.yml -R JoaoCarlos134/prosumer-ensembles`). The collector is idempotent: when today's file
  exists, it does nothing and nothing is committed. A new file is committed to `main` by `github-actions[bot]`;
  a failed run commits its failure line in `STATUS.log`.
- `verifica.yml` runs at **12:00 UTC**. If today's file is missing or empty it opens an issue labelled
  `coleta-falhou` (or comments on the one already open) and fails, so GitHub also sends an email. Close the issue
  once the cause is fixed. You then have up to 3 days to collect the missed day by hand before Open-Meteo deletes it.
- No artifacts and no caches: the data go into git, which does not use the account's Actions storage. Each file
  is ~250 KB, about 90 MB a year.
- Python 3.12 with `pandas==3.0.6` and `pyarrow==26.0.1` (`requirements.txt`), the versions that wrote the
  cluster files, so every file has the same schema.

### How to check

```sh
gh run list -R JoaoCarlos134/prosumer-ensembles --limit 6      # the last runs
tail -n 3 dados/STATUS.log                                     # after a git pull
gh issue list -R JoaoCarlos134/prosumer-ensembles --label coleta-falhou
```

### How to stop (and restart)

```sh
gh workflow disable coleta.yml -R JoaoCarlos134/prosumer-ensembles
gh workflow disable verifica.yml -R JoaoCarlos134/prosumer-ensembles
# restart: gh workflow enable coleta.yml / verifica.yml (same -R)
```

**Inactivity:** GitHub disables the schedules of a public repository after 60 days without activity. The daily
commit should count as activity, but if the schedules are ever disabled, the alert stops too (it is a schedule
itself); the Actions tab then shows the workflows as disabled. To re-enable: the
`enable` commands above, or the "Enable workflow" button on each workflow's page.

## Gaps

| Day | What happened |
|---|---|
| 2026-11-18 | First run, by hand, at 12:06 UTC (not 02:30). |
| 2026-12-04 | Collected 10 h late (12:32 UTC): the cluster admin restarted Slurm at 01:12 UTC and the pending job was dropped. |
| 2026-12-05 and 2026-12-06 | **Lost for good.** On 2026-12-04 at 13:36 UTC the admin cancelled every pending job on the cluster and the self-rescheduling chain died. |
| 2026-12-07 | The 02:30 issue is lost too; this day's file is the first GitHub Actions run, by hand, at 12:50 UTC (about 10 h late, like 04/12). |

From 2026-11-18 to 2026-12-04 the collection ran on a Slurm cluster; it moved here on 2026-12-07 because admin
restarts cancel pending jobs.

## Open questions

- **ICON-EPS looks biased:** about −2 kWh/m²/day (−40%) on daily GHI against ERA5 in the preliminary look, with a
  10-90% band that holds the truth only 16-30% of the time. It looks like a variable or processing problem in how its
  GHI comes through Open-Meteo rather than a bad model. It is still collected unchanged; check it before P3.

## Licence and attribution

- **Code** (`scripts/`, `analise/*.py`, the workflows): GNU AGPL-3.0-only, like `prosumer` ([`LICENSE`](LICENSE)).
- **Data** (`dados/ensembles/`, `analise/resultados_preliminares/`): weather data by
  [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
  from the models of ECMWF (IFS, AIFS), NOAA NCEP (GEFS), DWD (ICON-EPS) and ECCC (GEM). ERA5 in the preliminary
  analysis: Copernicus Climate Change Service, through the Open-Meteo archive. Reuse them under CC BY 4.0 with this
  attribution.
- No plant measurements are or will be in this repository: only forecasts at the rounded public coordinates above.
