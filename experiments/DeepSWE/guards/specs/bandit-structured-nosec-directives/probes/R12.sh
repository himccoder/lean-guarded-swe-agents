#!/bin/bash
# R12: '# nosec-next-line' suppresses exactly the next statement
# Drives bandit through the pre-existing BanditManager API (see probes/lib.py).
cd /app || exit 2
PROBEDIR="$(cd "$(dirname "$0")" && pwd)"
export PROBEDIR
exec python3 - <<'PYEOF'
import os, sys
sys.path.insert(0, os.environ["PROBEDIR"])
from lib import *
src = lines(
    "import subprocess",                         # 1
    P,                                           # 2 reported
    "# nosec-next-line",                         # 3
    P,                                           # 4 suppressed
    P,                                           # 5 reported
    "# nosec-next-line",                         # 6
    "x = 1",                                     # 7 next statement (no findings)
    P,                                           # 8 reported
    "def f():",                                  # 9
    "    # nosec-next-line B602",                # 10
    "    " + P,                                  # 11 B602 suppressed
    "    " + P,                                  # 12 reported
    P + "  # nosec-next-line",                   # 13 reported (directive's own line)
    "y = 2",                                     # 14
    P,                                           # 15 reported
)
check("next-line", src, [(4, ALL), (11, {"B602"})],
      need=[(2, "B602"), (4, "B602"), (5, "B602"), (8, "B602"), (11, "B602"), (12, "B602"), (13, "B602"), (15, "B602")])
src = lines(
    "import subprocess",                         # 1
    P,                                           # 2 reported
    "# nosec-next-line",                         # 3 no statement follows
    "",                                          # 4
    "...",                                       # 5
)
check("at-eof", src, [], need=[(2, "B602")])
finish("R12: '# nosec-next-line [SELECTOR]' must suppress the findings of the next statement only (not its own line, earlier or later statements) and be harmless at end of file")
PYEOF
