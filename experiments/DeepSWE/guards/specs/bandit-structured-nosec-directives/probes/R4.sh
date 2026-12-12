#!/bin/bash
# R4: indented nosec-begin without end auto-ends at a later line with smaller indentation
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
    "def f():",                                  # 2
    "    # nosec-begin",                         # 3
    "    " + P,                                  # 4 suppressed
    "    if True:",                              # 5
    "        " + P,                              # 6 suppressed (deeper)
    "    " + P,                                  # 7 suppressed (same indent)
    P,                                           # 8 reported (dedent ended region)
    "def g():",                                  # 9
    "    " + P,                                  # 10 reported (region does not resume)
    "class C:",                                  # 11
    "    def m(self):",                          # 12
    "        # nosec-begin B602",                # 13
    "        " + P,                              # 14 B602 suppressed
    "    def n(self):",                          # 15
    "        " + P,                              # 16 reported
)
check("auto-end", src, [(range(4, 8), ALL), (14, {"B602"})],
      need=[(4, "B602"), (8, "B602"), (10, "B602"), (14, "B602"), (16, "B602")])
finish("R4: an indented '# nosec-begin' without '# nosec-end' must end before the first later line with smaller indentation")
PYEOF
