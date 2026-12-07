"""PRELIMINARY look at the collected ensemble issues. NOT the P3 gate (that needs 2-3 months).

Truth: ERA5 GHI from the Open-Meteo historical archive (archive-api.open-meteo.com) at the same rounded sites,
asked for EXPLICITLY with `models=era5`. Without it the archive answers with its "best_match", which for recent
days is the ECMWF IFS forecast: the first version of this script (until 07/12/2026) did that by mistake and scored
the forecasts against IFS. ERA5 is a reanalysis, not a pyranometer (0.25 deg, smooths local cloud), and arrives
~5-7 days late: days without it are dropped. Plant generation is not used.

Only ON-TIME issues (`coletado_utc` between 02:00 and 03:59 UTC, the 23:30-local issue the app would have at
00:00) are scored. A late file (first run 18/11 12:06, 04/12 12:32, 07/12 12:50, any 06:17 safety run) is a
different issue: it can hold newer model cycles, and its local date shifts every lead. They are counted and listed.

Unit: daily GHI total (kWh/m2/day), local day (America/Sao_Paulo). Lead L = local target date - local date of
`coletado_utc` (L>=1 only; the 02:30 UTC run is 23:30 local of the day before, so L=1 is "tomorrow").
Per model, per lead: MAE of the ensemble MEAN, MAE of the CONTROL member (membro 0), and coverage of the
10-90% member band (calibrated = ~80%). Also the multi-model mean (mean of the 5 model means, where present).

  python analise_preliminar.py ENSEMBLES_DIR OUT_DIR
"""
import glob
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ens_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
TZ = "America/Sao_Paulo"
SITIOS = {"Cascavel": (-24.83, -53.65), "Curitiba": (-25.4284, -49.2733)}

d = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(ens_dir / "ens_*.parquet"))))
hora = d.coletado_utc.dt.hour
tardias = sorted({f"{t:%Y-%m-%d %H:%M}" for t in d.coletado_utc[(hora < 2) | (hora > 3)]})
d = d[(hora >= 2) & (hora <= 3)].copy()
d["emissao"] = d.coletado_utc   # one issue per file (two files can share a local date, e.g. 18/11 12:06 and 19/11 02:30 UTC)
d["data_local_coleta"] = d.coletado_utc.dt.tz_convert(TZ).dt.date
d["dia"] = d.ds.dt.tz_convert(TZ).dt.date
# daily total only where all 24 local hours are present for that member
g = d.groupby(["emissao", "data_local_coleta", "sitio", "modelo", "membro", "dia"]).ghi
dia = pd.DataFrame({"ghi": g.sum(min_count=1) / 1000.0, "n": g.count()}).reset_index()
dia = dia[dia.n == 24].drop(columns="n")
dia["lead"] = (pd.to_datetime(dia.dia) - pd.to_datetime(dia.data_local_coleta)).dt.days
dia = dia[dia.lead >= 1]

# truth
lo, hi = min(dia.dia), min(max(dia.dia), pd.Timestamp.now(tz=TZ).date() - pd.Timedelta(days=1))
# the archive refuses future dates; recent days come back as nulls (ERA5 lag) and are dropped below
obs = []
for s, (la, lon) in SITIOS.items():
    q = urllib.parse.urlencode({"latitude": la, "longitude": lon, "start_date": str(lo), "end_date": str(hi),
                                "hourly": "shortwave_radiation", "timezone": TZ, "models": "era5"})
    j = json.load(urllib.request.urlopen("https://archive-api.open-meteo.com/v1/archive?" + q, timeout=60))
    h = pd.DataFrame({"t": pd.to_datetime(j["hourly"]["time"]), "ghi": j["hourly"]["shortwave_radiation"]})
    h["dia"] = h.t.dt.date
    gg = h.groupby("dia").ghi
    o = pd.DataFrame({"obs": gg.sum(min_count=24) / 1000.0, "n": gg.count()}).reset_index()
    o = o[o.n == 24].dropna()
    o["sitio"] = s
    obs.append(o[["sitio", "dia", "obs"]])
obs = pd.concat(obs)
obs.to_csv(out / "verdade_era5_diaria.csv", index=False)

k = ["emissao", "sitio", "modelo", "dia", "lead"]
st = dia.groupby(k).ghi.agg(media="mean", p10=lambda x: x.quantile(.1), p90=lambda x: x.quantile(.9)).reset_index()
ctl = dia[dia.membro == 0].rename(columns={"ghi": "controle"})[k + ["controle"]]
st = st.merge(ctl, on=k, how="left").merge(obs, on=["sitio", "dia"])
mm = st.groupby(["emissao", "sitio", "dia", "lead"]).agg(media=("media", "mean"), obs=("obs", "first"),
                                                         n_modelos=("modelo", "nunique")).reset_index()
mm["modelo"] = "MULTI-MODELO (media das medias)"
st.to_csv(out / "previsao_vs_era5_por_emissao.csv", index=False)

st["e_media"] = (st.media - st.obs).abs()
st["e_ctl"] = (st.controle - st.obs).abs()
st["dentro"] = (st.obs >= st.p10) & (st.obs <= st.p90)
st["vies"] = st.media - st.obs
mm["e_media"] = (mm.media - mm.obs).abs()
faixa = pd.cut(st.lead, [0, 3, 7, 10, 16], labels=["1-3", "4-7", "8-10", "11-15"])
mfaixa = pd.cut(mm.lead, [0, 3, 7, 10, 16], labels=["1-3", "4-7", "8-10", "11-15"])
t = st.groupby(["modelo", faixa], observed=True).agg(
    n=("e_media", "size"), emissoes=("emissao", "nunique"), MAE_media=("e_media", "mean"),
    MAE_controle=("e_ctl", "mean"), vies_media=("vies", "mean"), cobertura_p10_p90=("dentro", "mean")).reset_index()
t2 = mm.groupby(["modelo", mfaixa], observed=True).agg(
    n=("e_media", "size"), emissoes=("emissao", "nunique"), MAE_media=("e_media", "mean")).reset_index()
t = pd.concat([t, t2]).rename(columns={"lead": "lead_dias"})
t["ganho_media_vs_controle_%"] = 100 * (1 - t.MAE_media / t.MAE_controle)
t = t.round(3)
t.to_csv(out / "resumo_por_lead.csv", index=False)
with open(out / "resumo_por_lead.txt", "w") as f:
    f.write(f"PRELIMINAR - {d.emissao.nunique()} emissoes ({min(d.emissao):%Y-%m-%d %H:%M} a {max(d.emissao):%Y-%m-%d %H:%M} UTC), verdade ERA5 "
            f"{obs.dia.min()}..{obs.dia.max()} (models=era5; ERA5 tem ~5-7 dias de atraso), 2 sitios. "
            f"Emissoes tardias fora da conta ({len(tardias)}): {', '.join(tardias) or 'nenhuma'}.\n"
            "GHI diario kWh/m2/dia; "
            f"media observada {obs.obs.mean():.2f}.\nn = pares (emissao x sitio x dia alvo), muito correlacionados; "
            "sem teste de significancia de proposito.\n\n")
    f.write(t.to_string(index=False))
print(open(out / "resumo_por_lead.txt").read())
