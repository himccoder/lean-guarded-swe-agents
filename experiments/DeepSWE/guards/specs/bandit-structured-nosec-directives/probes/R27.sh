#!/bin/bash
# R27: metrics: blanket -> nosec, resolved non-empty specific set -> skipped_tests (one per suppressed finding)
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
    P,                                           # 3 2 x nosec
    "# nosec-end",                               # 4
    "# nosec-next-line",                         # 5
    "x = eval('1')",                             # 6 1 x nosec
    "# nosec-next-line all",                     # 7
    PE,                                          # 8 3 x nosec
    P,                                           # 9 reported
)
check("blanket", src, [(3, ALL), (6, ALL), (8, ALL)], metrics=(6, 0),
      need=[(3, "B602"), (6, "B307"), (8, "B307"), (9, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-begin B602",                        # 2
    P,                                           # 3 1 x skipped_tests
    "# nosec-end",                               # 4
    "# nosec-next-line B6*",                     # 5
    PE,                                          # 6 2 x skipped_tests
    "# nosec-next-line B307",                    # 7
    "x = eval('1')",                             # 8 1 x skipped_tests
    "# nosec-next-line !B602",                   # 9 resolves to a specific set
    P,                                           # 10 B607: 1 x skipped_tests
    "# nosec-begin (B6* | B307) - B602",         # 11 specific
    PE,                                          # 12 B607+B307: 2 x skipped_tests
    "# nosec-end",                               # 13
)
check("specific", src, [(3, {"B602"}), (6, {"B602", "B607"}), (8, {"B307"}), (10, {"B607"}), (12, {"B607", "B307"})],
      metrics=(0, 7), need=[(3, "B607"), (6, "B307"), (8, "B307"), (10, "B602"), (12, "B602")])
finish("R27: every finding suppressed by a blanket directive (no selector, 'all') adds 1 to metrics 'nosec'; by a selector resolving to a specific set (incl. '!B602', 'B6*'), 1 to 'skipped_tests'")
PYEOF
