"""Rewrite the README status line from dados/STATUS.log (run by the coleta workflow after each collection).

    python status_readme.py STATUS.log README.md

Between the markers <!-- status --> and <!-- /status -->: the last file collected (last "ok" line) and, when the
last run failed, that failure.
"""

import re
import sys
from pathlib import Path

log, readme = Path(sys.argv[1]), Path(sys.argv[2])
lines = [x for x in log.read_text(encoding="utf-8").splitlines() if "coleta_ensembles:" in x]
ok = [x for x in lines if "coleta_ensembles: ok " in x]
status = "no file collected yet"
if ok:
    m = re.match(r"(\S+ \S+) UTC coleta_ensembles: ok (\S+?), (\d+) linhas", ok[-1])
    status = f"last file `{m[2]}`, {int(m[3]):,} rows, collected {m[1]} UTC" if m else ok[-1]
if lines and lines[-1] not in ok:
    status += f"; **last run failed**: `{lines[-1][:160]}`"
text = readme.read_text(encoding="utf-8")
new = re.sub(r"<!-- status -->.*?<!-- /status -->", f"<!-- status -->{status}<!-- /status -->", text, flags=re.S)
if new != text:
    readme.write_text(new, encoding="utf-8", newline="\n")
print(status)
