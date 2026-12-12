#!/bin/bash
# R5: auto-end uses the directive line's leading whitespace, not the comment column; unindented unterminated regions run to EOF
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
    "    x = 1  # nosec-begin",                  # 3 line indent 4, comment column 11
    "    " + P,                                  # 4 suppressed (indent 4 is not smaller than 4)
    "    if x:",                                 # 5
    "        " + P,                              # 6 suppressed
    P,                                           # 7 reported (indent 0 < 4)
    "y = 2  # nosec-begin B602",                 # 8 unindented line -> runs to EOF
    "def g():",                                  # 9
    "    " + P,                                  # 10 B602 suppressed
    P,                                           # 11 B602 suppressed
)
check("indent-of-line", src, [(range(4, 7), ALL), (range(10, 12), {"B602"})],
      need=[(4, "B602"), (7, "B602"), (10, "B602"), (11, "B602")])
src = lines(
    "import subprocess",                         # 1
    P,                                           # 2 reported
    "# nosec-begin",                             # 3 unindented, never ended
    "def f():",                                  # 4
    "    " + P,                                  # 5 suppressed
    "class C:",                                  # 6
    "    def m(self):",                          # 7
    "        x = eval('1')",                     # 8 suppressed
    P,                                           # 9 suppressed
    "subprocess.Popen('ls *',",                  # 10 suppressed (last statement of the file)
    "                 shell=True)",              # 11 suppressed
)
check("to-eof", src, [(range(4, 12), ALL)], need=[(2, "B602"), (5, "B602"), (8, "B307"), (10, "B607"), (11, "B602")])
finish("R5: region auto-end compares with the leading whitespace of the directive's line (not the comment column); a region begun on an unindented line without '# nosec-end' runs to end of file")
PYEOF
