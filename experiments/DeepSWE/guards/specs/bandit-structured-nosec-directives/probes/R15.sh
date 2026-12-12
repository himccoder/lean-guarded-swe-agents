#!/bin/bash
# R15: selector tokens (test IDs, test names) and the special selectors (omitted, empty, all, none)
# Drives bandit through the pre-existing BanditManager API (see probes/lib.py).
cd /app || exit 2
PROBEDIR="$(cd "$(dirname "$0")" && pwd)"
export PROBEDIR
exec python3 - <<'PYEOF'
import os, sys
sys.path.insert(0, os.environ["PROBEDIR"])
from lib import *
src = lines(
    "import subprocess",                                         # 1
    "# nosec-begin B602",                                        # 2
    PE,                                                          # 3 only B602 suppressed
    "# nosec-end",                                               # 4
    "# nosec-next-line B307",                                    # 5
    PE,                                                          # 6 only B307 suppressed
    "# nosec-next-line subprocess_popen_with_shell_equals_true", # 7 test name
    PE,                                                          # 8 only B602 suppressed
    "# nosec-begin start_process_with_partial_path",             # 9 test name
    PE,                                                          # 10 only B607 suppressed
    "# nosec-end",                                               # 11
    PE,                                                          # 12 reported
)
check("ids/names", src, [(3, {"B602"}), (6, {"B307"}), (8, {"B602"}), (10, {"B607"})],
      need=[(3, "B602"), (3, "B607"), (3, "B307"), (6, "B307"), (8, "B602"), (10, "B607"), (12, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-next-line",                         # 2 omitted
    PE,                                          # 3 all suppressed
    "# nosec-next-line   ",                      # 4 empty selector (trailing spaces)
    PE,                                          # 5 all suppressed
    "# nosec-begin",                             # 6
    PE,                                          # 7 all suppressed
    "assert eval('1')",                          # 8 all suppressed
    "# nosec-end",                               # 9
    "# nosec-next-line all",                     # 10
    PE,                                          # 11 all suppressed
    PE,                                          # 12 reported
    "# nosec-begin all",                         # 13
    PE,                                          # 14 all suppressed
    "assert eval('1')",                          # 15 all suppressed
    "# nosec-end",                               # 16
    PE,                                          # 17 reported
)
check("omitted/empty/all", src, [(3, ALL), (5, ALL), (7, ALL), (8, ALL), (11, ALL), (14, ALL), (15, ALL)],
      need=[(3, "B307"), (5, "B602"), (8, "B101"), (11, "B607"), (12, "B602"), (15, "B101"), (17, "B602")])
src = lines(
    "import subprocess",                         # 1
    "# nosec-next-line none",                    # 2
    PE,                                          # 3 reported
    "# nosec-begin none",                        # 4
    PE,                                          # 5 reported
    "assert eval('1')",                          # 6 reported
    "# nosec-end",                               # 7
    PE,                                          # 8 reported
)
check("none", src, [], need=[(3, "B602"), (5, "B607"), (6, "B101")], metrics=(0, 0))
finish("R15: a selector written right after the keyword selects test IDs (B602) or names (subprocess_popen_with_shell_equals_true); omitted/empty/'all' suppress every test; 'none' suppresses nothing")
PYEOF
