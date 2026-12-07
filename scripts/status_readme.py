"""Rewrite the README status line from dados/STATUS.log (run by the coleta workflow after each collection).

    python status_readme.py STATUS.log README.md

Between the markers <!-- status --> and <!-- /status -->: the last file collected (last "ok" line) and, when the
last run failed, that failure.
"""

import re
import sys
from pathlib import Path


def status_line(log_text: str) -> str:
    """The status text for the README, from the whole STATUS.log."""
    lines = [x for x in log_text.splitlines() if "coleta_ensembles:" in x]
    ok = [x for x in lines if "coleta_ensembles: ok " in x]
    status = "no file collected yet"
    if ok:
        m = re.match(r"(\S+ \S+) UTC coleta_ensembles: ok (\S+?), (\d+) linhas", ok[-1])
        status = f"last file `{m[2]}`, {int(m[3]):,} rows, collected {m[1]} UTC" if m else ok[-1]
    if lines and lines[-1] not in ok:
        status += f"; **last run failed**: `{lines[-1][:160]}`"
    return status


def rewrite(readme_text: str, status: str) -> str:
    """Put `status` between the markers (a function as replacement: backslashes in `status` stay literal)."""
    return re.sub(r"<!-- status -->.*?<!-- /status -->", lambda _: f"<!-- status -->{status}<!-- /status -->",
                  readme_text, flags=re.S)


def main() -> int:
    log, readme = Path(sys.argv[1]), Path(sys.argv[2])
    status = status_line(log.read_text(encoding="utf-8"))
    text = readme.read_text(encoding="utf-8")
    new = rewrite(text, status)
    if new != text:
        readme.write_text(new, encoding="utf-8", newline="\n")
    print(status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
