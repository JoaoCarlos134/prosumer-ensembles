"""Tests of the scripts the workflows run (python -m pytest tests)."""

import importlib.util
from pathlib import Path

import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dados" / "ensembles"


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


verifica = _load("verifica_dia", "verifica_dia.py")
status = _load("status_readme", "status_readme.py")
coletor = _load("coletor", "10_coleta_ensembles.py")

OK = ("2026-12-03 02:31 UTC coleta_ensembles: ok ens_2026-12-03.parquet, 148992 linhas, membros {'x': 1}")


# --- verifica_dia -------------------------------------------------------------------------------------------------

def test_every_collected_file_passes_the_check():
    files = sorted(DATA.glob("ens_*.parquet"))
    assert len(files) >= 18
    for f in files:
        assert verifica.check(f) == [], f.name


def test_missing_and_empty_files_are_problems(tmp_path):
    assert verifica.check(tmp_path / "ens_2026-12-05.parquet") == ["missing"]
    empty = tmp_path / "ens_e.parquet"
    pd.read_parquet(DATA / "ens_2026-12-03.parquet").head(0).to_parquet(empty)
    assert verifica.check(empty) == ["0 rows"]
    broken = tmp_path / "ens_b.parquet"
    broken.write_bytes(b"not a parquet")
    assert verifica.check(broken)[0].startswith("unreadable")


def test_a_dropped_model_or_a_model_without_ghi_is_a_problem(tmp_path):
    x = pd.read_parquet(DATA / "ens_2026-12-03.parquet")
    dropped = tmp_path / "ens_d.parquet"
    x[x.modelo != "ecmwf_ifs025_ensemble"].to_parquet(dropped)
    problems = verifica.check(dropped)
    assert any("rows" in p for p in problems) and any("members" in p for p in problems)
    no_ghi = tmp_path / "ens_n.parquet"
    y = x.copy()
    y.loc[y.modelo == "gem_global_ensemble", "ghi"] = float("nan")
    y.to_parquet(no_ghi)
    assert verifica.check(no_ghi) == ["no GHI at all from ['gem_global_ensemble']"]


def test_main_exit_codes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["verifica_dia.py", str(DATA), "2026-12-03"])
    assert verifica.main() == 0
    monkeypatch.setattr("sys.argv", ["verifica_dia.py", str(DATA), "2026-12-05"])
    assert verifica.main() == 1
    assert "problem: ens_2026-12-05.parquet: missing" in capsys.readouterr().out


# --- status_readme ------------------------------------------------------------------------------------------------

def test_status_line_ok_and_failed():
    assert status.status_line(OK) == "last file `ens_2026-12-03.parquet`, 148,992 rows, collected 2026-12-03 02:31 UTC"
    failed = OK + "\n2026-12-04 02:30 UTC coleta_ensembles: FALHOU (HTTP Error 503)"
    expected = "**last run failed**: `2026-12-04 02:30 UTC coleta_ensembles: FALHOU (HTTP Error 503)`"
    assert status.status_line(failed).endswith(expected)
    assert status.status_line("") == "no file collected yet"


def test_a_backslash_in_a_failure_does_not_crash_the_rewrite():
    # regression: re.sub read the replacement as a template and raised "bad escape \d" (review of 2026-12-07)
    msg = r"2026-12-04 02:30 UTC coleta_ensembles: FALHOU (C:\data\x.parquet)"
    line = status.status_line(OK + "\n" + msg)
    new = status.rewrite("a <!-- status -->old<!-- /status --> b", line)
    assert new == f"a <!-- status -->{line}<!-- /status --> b"
    assert r"C:\data\x.parquet" in new


def test_the_readme_has_the_markers():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.count("<!-- status -->") == 1 and text.count("<!-- /status -->") == 1


# --- the collector's parsing -------------------------------------------------------------------------------------

def test_long_format_from_an_open_meteo_answer():
    d = {"hourly": {
        "time": ["2026-12-08T00:00", "2026-12-08T01:00"],
        "shortwave_radiation_gem_global_ensemble": [0.0, 10.0],
        "shortwave_radiation_member01_gem_global_ensemble": [1.0, None],
        "temperature_2m_gem_global_ensemble": [20.0, 21.0],
        "temperature_2m_member01_gem_global_ensemble": [19.0, 20.5],
        "shortwave_radiation_ncep_gefs025": [5.0, 6.0],
        "temperature_2m_ncep_gefs025": [18.0, 18.5],
    }}
    t = pd.Timestamp("2026-12-07 02:30", tz="UTC")
    x = coletor._longo(d, "Cascavel", t)
    assert len(x) == 6                                   # (gem 2 members + gefs 1) x 2 hours, no cross product
    assert set(x.columns) == {"sitio", "modelo", "membro", "ds", "ghi", "temp", "coletado_utc"}
    m1 = x[(x.modelo == "gem_global_ensemble") & (x.membro == 1)].sort_values("ds")
    assert m1.ghi.tolist()[0] == 1.0 and pd.isna(m1.ghi.tolist()[1]) and m1.temp.tolist() == [19.0, 20.5]
    assert str(x.ds.dt.tz) == "UTC"


def test_the_collector_keeps_the_rounded_public_sites():
    assert coletor.SITIOS_PADRAO == {"Cascavel": (-24.83, -53.65), "Curitiba": (-25.4284, -49.2733)}


def test_every_file_has_the_same_arrow_schema():
    import pyarrow.parquet as pq

    schemas = {str(pq.read_schema(f).remove_metadata()) for f in DATA.glob("ens_*.parquet")}
    assert len(schemas) == 1, schemas
