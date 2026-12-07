"""Check one day's file (run by the verifica workflow at 12:00 UTC).

    python verifica_dia.py DADOS_DIR YYYY-MM-DD

Prints one line, `ok: ...` or `problem: ...`, and exits 0 when the file is as expected, 1 otherwise. A problem is:
the file is missing, unreadable or empty, or it is degraded (rows, sites or members per model differ from the
usual issue, or a model has no GHI at all). Any of these opens or comments on the alert issue.
"""

import sys
from pathlib import Path

import pandas as pd

ROWS = 148_992
SITES = {"Cascavel", "Curitiba"}
MEMBERS = {
    "ecmwf_aifs025_ensemble": 51,
    "ecmwf_ifs025_ensemble": 51,
    "gem_global_ensemble": 21,
    "icon_seamless_eps": 40,
    "ncep_gefs025": 31,
}


def check(path: Path) -> list[str]:
    """Return the problems found in one file (empty list = as expected)."""
    if not path.exists():
        return ["missing"]
    try:
        x = pd.read_parquet(path)
    except Exception as e:  # a broken file is a problem to report, not a crash
        return [f"unreadable ({type(e).__name__}: {e})"]
    if len(x) == 0:
        return ["0 rows"]
    problems = []
    if len(x) != ROWS:
        problems.append(f"{len(x)} rows, not {ROWS}")
    if set(x.sitio) != SITES:
        problems.append(f"sites {sorted(set(x.sitio))}")
    members = x.groupby("modelo").membro.nunique().to_dict()
    if members != MEMBERS:
        problems.append(f"members {members}")
    with_ghi = x.groupby("modelo").ghi.apply(lambda s: s.notna().any())
    if not with_ghi.all():
        problems.append(f"no GHI at all from {sorted(with_ghi[~with_ghi].index)}")
    return problems


def main() -> int:
    folder, day = Path(sys.argv[1]), sys.argv[2]
    path = folder / f"ens_{day}.parquet"
    problems = check(path)
    if problems:
        print(f"problem: {path.name}: " + "; ".join(problems))
        return 1
    print(f"ok: {path.name}: {ROWS:,} rows, members as expected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
