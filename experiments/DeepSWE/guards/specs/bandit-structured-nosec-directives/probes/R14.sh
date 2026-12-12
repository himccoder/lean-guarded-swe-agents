#!/bin/bash
# R14: directive keywords are case-insensitive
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
    "# NOSEC-BEGIN B602",                        # 2
    P,                                           # 3 B602 suppressed
    "# NoSec-End",                               # 4
    P,                                           # 5 reported
    "# NOSEC-NEXT-LINE",                         # 6
    P,                                           # 7 suppressed
    P,                                           # 8 reported
    "# Nosec-Begin",                             # 9
    P,                                           # 10 suppressed
    "# NOSEC-END",                               # 11
    P,                                           # 12 reported
    "# nosec-Next-Line B607",                    # 13
    P,                                           # 14 B607 suppressed
)
check("case", src, [(3, {"B602"}), (7, ALL), (10, ALL), (14, {"B607"})],
      need=[(3, "B602"), (5, "B602"), (7, "B602"), (8, "B602"), (10, "B602"), (12, "B602"), (14, "B607")])
finish("R14: nosec-begin / nosec-end / nosec-next-line must be recognised in any letter case (e.g. '# NOSEC-BEGIN B602', '# NoSec-End')")
PYEOF
