#!/bin/bash
# R1: nosec-begin/nosec-end suppress the region between them (API and CLI)
# Drives bandit through the pre-existing BanditManager API (see probes/lib.py).
cd /app || exit 2
PROBEDIR="$(cd "$(dirname "$0")" && pwd)"
export PROBEDIR
exec python3 - <<'PYEOF'
import os, sys
sys.path.insert(0, os.environ["PROBEDIR"])
from lib import *
from lib import _last, _failures
src = lines(
    "import subprocess",            # 1
    P,                              # 2 reported
    "# nosec-begin",                # 3
    P,                              # 4 suppressed
    "x = eval('1')",                # 5 suppressed
    P,                              # 6 suppressed
    "# nosec-end",                  # 7
    P,                              # 8 reported
)
check("region", src, [(range(4, 7), ALL)], need=[(4, "B602"), (5, "B307"), (8, "B602")])
exp = _last.get("exp")
if exp is not None and not _failures:
    got, err = scan_cli(src)
    if got is None:
        fail("[cli] " + err)
    else:
        got = collections.Counter({k: v for k, v in got.items()})
        if got != exp:
            fail(f"[cli] `bandit -f json fixture.py`: expected findings {sorted(exp)}, got {sorted(got)}")
finish("R1: '# nosec-begin' ... '# nosec-end' must suppress all findings on the lines in between and nothing outside")
PYEOF
