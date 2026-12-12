#!/bin/bash
# R13: '# nosec-next-line' skips blank, comment-only, grouping-token-only and ellipsis-only lines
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
    "# nosec-next-line",                         # 2
    "",                                          # 3
    "# an ordinary comment",                     # 4
    "",                                          # 5
    P,                                           # 6 suppressed
    P,                                           # 7 reported
    "def f():",                                  # 8
    "    # nosec-next-line B602",                # 9
    "",                                          # 10
    "        # an indented comment",             # 11
    "    # another comment",                     # 12
    "    " + P,                                  # 13 B602 suppressed
    "    " + P,                                  # 14 reported
)
check("blank/comment", src, [(6, ALL), (13, {"B602"})], need=[(6, "B602"), (7, "B602"), (13, "B602"), (14, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-next-line",                         # 2
    "...",                                       # 3 ellipsis-only line: skipped
    P,                                           # 4 suppressed
    P,                                           # 5 reported
    "foo = dict(",                               # 6
    "    a=1,",                                  # 7
    "    # nosec-next-line",                     # 8
    ")",                                         # 9 grouping-only line: skipped
    P,                                           # 10 suppressed
    P,                                           # 11 reported
    "bar = list([",                              # 12
    "    1,",                                    # 13
    "    # nosec-next-line",                     # 14
    "])",                                        # 15 grouping-only line: skipped
    P,                                           # 16 suppressed
    P,                                           # 17 reported
    "# nosec-next-line",                         # 18
    "(",                                         # 19 grouping-only line: skipped
    "    " + P,                                  # 20 suppressed
    ")",                                         # 21
    P,                                           # 22 reported
)
check("grouping/ellipsis", src, [(4, ALL), (10, ALL), (16, ALL), (20, ALL)],
      need=[(4, "B602"), (5, "B602"), (10, "B602"), (16, "B602"), (20, "B602"), (22, "B602")])
finish("R13: when locating the target of '# nosec-next-line', blank lines, comment-only lines and lines holding only ( ) [ ] { } or ... must be skipped")
PYEOF
