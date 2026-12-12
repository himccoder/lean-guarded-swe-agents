#!/bin/bash
# R8: '# nosec-end' semantics: closes the most recent active region, before its own line; extra text ignored; unmatched ends do nothing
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
    "# nosec-begin B607",                        # 3
    P,                                           # 4 (union; checked by R25)
    "# nosec-end",                               # 5 ends the B607 region
    P,                                           # 6 B602 suppressed, B607 reported
    "# nosec-end",                               # 7 ends the B602 region
    P,                                           # 8 reported
    "# nosec-begin B602",                        # 9 outer, unindented
    "def f():",                                  # 10
    "    # nosec-begin B607",                    # 11 inner, indented
    "    " + P,                                  # 12 (union; checked by R25)
    P,                                           # 13 inner auto-ended: B602 suppressed, B607 reported
    "# nosec-end",                               # 14 ends the outer (only active) region
    P,                                           # 15 reported
)
check("most-recent-active", src, [(6, {"B602"}), (13, {"B602"})],
      need=[(6, "B602"), (6, "B607"), (8, "B602"), (13, "B607"), (15, "B602")], dontcare=(4, 12))
src = lines(
    "import subprocess",                         # 1
    "# nosec-begin",                             # 2
    P,                                           # 3 suppressed
    P + "  # nosec-end",                         # 4 reported (region ends before this line)
    P,                                           # 5 reported
    "# nosec-begin B602",                        # 6
    "# nosec-begin B607",                        # 7
    P,                                           # 8 (union; checked by R25)
    "# nosec-end B602",                          # 9 text ignored: ends the most recent (B607) region
    P,                                           # 10 B602 suppressed, B607 reported
    "# nosec-end because it was reviewed",       # 11 ends the B602 region
    P,                                           # 12 reported
    "# nosec-begin",                             # 13
    P,                                           # 14 suppressed
    P + "  # nosec-end B607",                    # 15 reported: ends region; text is not a selector
    P,                                           # 16 reported
)
check("end-line/extra-text", src, [(3, ALL), (10, {"B602"}), (14, ALL)],
      need=[(3, "B602"), (4, "B602"), (5, "B602"), (10, "B607"), (12, "B602"), (15, "B607"), (16, "B602")],
      dontcare=(8,))
src = lines(
    "import subprocess",                         # 1
    "# nosec-end",                               # 2 unmatched
    P,                                           # 3 reported
    "# nosec-begin B602",                        # 4
    P,                                           # 5 B602 suppressed
    "# nosec-end",                               # 6
    "# nosec-end",                               # 7 unmatched
    P,                                           # 8 reported
    "# nosec-begin B607",                        # 9 still works after unmatched ends
    P,                                           # 10 B607 suppressed (to EOF)
)
check("unmatched-end", src, [(5, {"B602"}), (10, {"B607"})],
      need=[(3, "B602"), (5, "B602"), (8, "B602"), (10, "B607")])
finish("R8: '# nosec-end' must close the most recently started still-active region, effective before its own line; text after it is ignored; an unmatched end does nothing")
PYEOF
