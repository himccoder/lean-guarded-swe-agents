#!/bin/bash
# R11: suppressions are statement-wide (regions, incl. a nosec-end inside the statement, and next-line)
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
    "# nosec-begin",                             # 2
    P,                                           # 3 suppressed
    "subprocess.Popen('ls *',",                  # 4 B607 here, in region
    "                 # nosec-end",              # 5 end inside the statement
    "                 shell=True)",              # 6 B602 here: suppressed (statement-wide)
    P,                                           # 7 reported
    "# nosec-begin B602",                        # 8
    "subprocess.Popen(",                         # 9 B607 here: reported (not selected)
    "    'ls *',",                               # 10
    "    # nosec-end",                           # 11
    "    shell=True,",                           # 12 B602 here: suppressed (statement-wide)
    ")",                                         # 13
    P,                                           # 14 reported
)
check("region", src, [(3, ALL), (4, ALL), (6, ALL), (12, {"B602"})],
      need=[(4, "B607"), (6, "B602"), (9, "B607"), (12, "B602"), (14, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-next-line",                         # 2
    "subprocess.Popen('ls *',",                  # 3 B607 suppressed
    "                 shell=True)",              # 4 B602 suppressed
    P,                                           # 5 reported
    "# nosec-next-line B602",                    # 6
    "subprocess.Popen(",                         # 7 B607 reported (not selected)
    "    'ls *',",                               # 8
    "    shell=True,",                           # 9 B602 suppressed
    ")",                                         # 10
    P,                                           # 11 reported
)
check("next-line", src, [(range(3, 5), ALL), (9, {"B602"})],
      need=[(3, "B607"), (4, "B602"), (7, "B607"), (9, "B602"), (11, "B602")])
finish("R11: suppression is statement-wide: if any line of a multi-line statement is covered (region, even when '# nosec-end' falls inside the statement, or '# nosec-next-line'), all its findings for the selected tests are suppressed")
PYEOF
