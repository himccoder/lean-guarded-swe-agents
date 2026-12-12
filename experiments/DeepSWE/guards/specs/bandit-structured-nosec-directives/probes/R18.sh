#!/bin/bash
# R18: selector expressions: glob IDs, space/comma lists, | & - ! (), and the plain-union fallback for unparseable selectors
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
    "# nosec-next-line B6*",                     # 2 glob
    PE,                                          # 3 B602+B607 suppressed, B307 reported
    "# nosec-begin B60*",                        # 4 glob
    PE,                                          # 5 B602+B607 suppressed
    "# nosec-end",                               # 6
    "# nosec-next-line B602 B307",               # 7 space list
    PE,                                          # 8 B602+B307 suppressed
    "# nosec-next-line B602,B307",               # 9 comma list
    PE,                                          # 10 B602+B307 suppressed
    "# nosec-begin B607 , B307",                 # 11 mixed list
    PE,                                          # 12 B607+B307 suppressed
    "# nosec-end",                               # 13
    "# nosec-next-line B602 | B307",             # 14 union operator
    PE,                                          # 15 B602+B307 suppressed
    PE,                                          # 16 reported
)
s = {"B602", "B307"}
check("glob/lists/|", src, [(3, {"B602", "B607"}), (5, {"B602", "B607"}), (8, s), (10, s), (12, {"B607", "B307"}), (15, s)],
      need=[(3, "B602"), (3, "B607"), (3, "B307"), (8, "B607"), (12, "B602"), (15, "B607"), (16, "B602")])
src = lines(
    "import subprocess",                                  # 1
    "# nosec-next-line B6* & B607",                       # 2 intersection
    PE,                                                   # 3 only B607 suppressed
    "# nosec-next-line B6* - B602",                       # 4 difference
    PE,                                                   # 5 only B607 suppressed
    "# nosec-begin B60* - B607",                          # 6 difference
    PE,                                                   # 7 only B602 suppressed
    "# nosec-end",                                        # 8
    "# nosec-next-line !B602",                            # 9 negation
    P,                                                    # 10 B607 suppressed, B602 reported
    "# nosec-begin !B607",                                # 11 negation
    P,                                                    # 12 B602 suppressed, B607 reported
    "assert True",                                        # 13 B101 suppressed
    "# nosec-end",                                        # 14
    "# nosec-next-line (B6* | B307) - (B602 | B307)",     # 15 grouping
    PE,                                                   # 16 only B607 suppressed
    "# nosec-next-line (B602 | B307) & B307",             # 17 grouping
    PE,                                                   # 18 only B307 suppressed
    PE,                                                   # 19 reported
)
check("& - ! ()", src, [(3, {"B607"}), (5, {"B607"}), (7, {"B602"}), (10, {"B607"}), (12, {"B602"}),
                        (13, {"B101"}), (16, {"B607"}), (18, {"B307"})],
      need=[(3, "B602"), (3, "B307"), (5, "B602"), (7, "B607"), (10, "B602"), (12, "B607"), (13, "B101"),
            (16, "B602"), (16, "B307"), (18, "B602"), (19, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-next-line B602 & ( B307",           # 2 unbalanced -> union {B602, B307}
    PE,                                          # 3 B602+B307 suppressed, B607 reported
    "# nosec-begin B607 | & B307",               # 4 missing operand -> union {B607, B307}
    PE,                                          # 5 B607+B307 suppressed
    "# nosec-end",                               # 6
    PE,                                          # 7 reported
)
check("fallback", src, [(3, {"B602", "B307"}), (5, {"B607", "B307"})],
      need=[(3, "B602"), (3, "B607"), (3, "B307"), (5, "B602"), (7, "B602")])
finish("R18: selector expressions: 'B6*' matches IDs by prefix; space/comma lists and '|' union; '&' intersects; '-' subtracts; '!X' = all enabled tests except X; parentheses group; an unparseable selector (e.g. 'B602 & ( B307') = union of its tokens")
PYEOF
