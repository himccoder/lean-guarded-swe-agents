#!/bin/bash
# R25: all applicable suppressions are combined; a blanket one dominates (and is counted as nosec)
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
    "# nosec-begin B602",                        # 2
    "# nosec-next-line B607",                    # 3
    PE,                                          # 4 region B602 + next-line B607
    PE + "  # nosec B307",                       # 5 region B602 + inline B307
    "# nosec-begin B307",                        # 6 nested region
    PE,                                          # 7 B602 + B307
    "# nosec-end",                               # 8
    "# nosec-end",                               # 9
    "# nosec-next-line B602",                    # 10
    "# nosec-next-line B307",                    # 11 both target line 12
    PE,                                          # 12 B602 + B307
    "# nosec-next-line B607",                    # 13
    PE + "  # nosec B602",                       # 14 next-line B607 + inline B602
    PE,                                          # 15 reported
)
check("union", src, [(4, {"B602", "B607"}), (5, {"B602", "B307"}), (7, {"B602", "B307"}),
                     (12, {"B602", "B307"}), (14, {"B607", "B602"})],
      need=[(4, "B307"), (5, "B607"), (7, "B607"), (12, "B607"), (14, "B307"), (15, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-begin B602",                        # 2
    "# nosec-next-line",                         # 3
    P,                                           # 4 blanket dominates: 2 x nosec
    P,                                           # 5 B602 only: 1 x skipped_tests; B607 reported
    "# nosec-end",                               # 6
    "# nosec-begin",                             # 7
    P + "  # nosec B602",                        # 8 blanket region + specific inline: 2 x nosec
    "# nosec-next-line B607",                    # 9
    P,                                           # 10 blanket region + specific next-line: 2 x nosec
    "# nosec-end",                               # 11
    P,                                           # 12 reported
)
check("blanket-dominates", src, [(4, ALL), (5, {"B602"}), (8, ALL), (10, ALL)], metrics=(6, 1),
      need=[(4, "B607"), (5, "B607"), (8, "B607"), (10, "B602"), (12, "B602")])
finish("R25: a finding covered by several suppressions (regions, next-line, inline # nosec) is suppressed for the union of their selectors; if any is blanket, all its findings are suppressed and counted as 'nosec'")
PYEOF
