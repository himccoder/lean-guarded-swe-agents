#!/bin/bash
# R24: with ignore-nosec, region and next-line directives (and inline nosec) suppress nothing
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
    "import subprocess",                         # 1
    "# nosec-begin",                             # 2
    PE,                                          # 3
    "# nosec-end",                               # 4
    "# nosec-begin B602",                        # 5 unterminated
    "# nosec-next-line",                         # 6
    PE,                                          # 7
    "# nosec-next-line B607",                    # 8
    PE + "  # nosec",                            # 9
    "def f():",                                  # 10
    "    # nosec-begin !B101",                   # 11
    "    assert eval('1')",                      # 12
)
need = [(3, "B602"), (7, "B607"), (9, "B307"), (12, "B101")]
check("ignore_nosec attribute", src, [], need=need, metrics=(0, 0), ignore_nosec=True, ignore_via="attr")
check("BanditManager(ignore_nosec=True)", src, [], need=need, metrics=(0, 0), ignore_nosec=True, ignore_via="ctor")
exp = _last.get("exp")
if exp is not None and not _failures:
    got, totals = scan_cli(src, ["--ignore-nosec"])
    if got is None:
        fail("[cli] " + totals)
    elif got != exp:
        fail(f"[cli] `bandit --ignore-nosec -f json fixture.py`: expected all {sum(exp.values())} findings, got {sum(got.values())}; missing {sorted(set(exp) - set(got))}")
finish("R24: with ignore-nosec (BanditManager ignore_nosec / CLI --ignore-nosec) nosec-begin and nosec-next-line directives must suppress nothing")
PYEOF
