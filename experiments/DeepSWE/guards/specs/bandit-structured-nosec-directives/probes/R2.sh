#!/bin/bash
# R2: the line carrying '# nosec-begin' is not suppressed; the region starts on the next line (not retroactive)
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
    P,                                           # 2 reported (before any region)
    "subprocess.Popen('ls *',",                  # 3 reported (statement just before the begin)
    "                 shell=True)",              # 4 reported
    "# nosec-begin",                             # 5
    P,                                           # 6 suppressed (first line after the begin)
    "# nosec-end",                               # 7
    P + "  # nosec-begin",                       # 8 reported (directive line)
    P,                                           # 9 (region; not checked here)
    "# nosec-end",                               # 10
    P + "  # nosec-begin B602",                  # 11 reported (directive line)
    P,                                           # 12 (region; not checked here)
    "# nosec-end",                               # 13
    P,                                           # 14 reported
)
check("begin-line", src, [(6, ALL)],
      need=[(2, "B602"), (3, "B607"), (4, "B602"), (6, "B602"), (8, "B602"), (11, "B602"), (14, "B602")],
      dontcare=(9, 12))
finish("R2: '# nosec-begin [SELECTOR]' must not suppress anything on its own line or on earlier lines; the region starts on the next line")
PYEOF
