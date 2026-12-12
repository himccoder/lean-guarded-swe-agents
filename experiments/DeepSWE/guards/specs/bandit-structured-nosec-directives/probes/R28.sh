#!/bin/bash
# R28: existing inline '# nosec' behaviour is preserved (findings and metrics)
# Drives bandit through the pre-existing BanditManager API (see probes/lib.py).
cd /app || exit 2
PROBEDIR="$(cd "$(dirname "$0")" && pwd)"
export PROBEDIR
exec python3 - <<'PYEOF'
import os, sys
sys.path.insert(0, os.environ["PROBEDIR"])
from lib import *
src = lines(
    "import subprocess  # nosec: import_subprocess",                         # 1 B404 suppressed
    P + "  # nosec",                                                         # 2 all suppressed
    P + "  #nosec",                                                          # 3 all suppressed
    P + "  # nosec: B602",                                                   # 4 B602 suppressed
    P + "  # nosec B602, B607",                                              # 5 both suppressed
    P + "  # nosec B602 B607",                                               # 6 both suppressed
    P + "  # nosec subprocess_popen_with_shell_equals_true",                 # 7 B602 suppressed
    P + "  # type: ignore # nosec B607 # noqa: E501",                        # 8 B607 suppressed
    "subprocess.Popen('#nosec', shell=True)",                                # 9 reported (string)
    "subprocess.Popen('ls *',  # nosec B607",                                # 10 B607 suppressed
    "                 shell=True)",                                          # 11 B602 reported
    "subprocess.Popen('ls *',",                                              # 12 suppressed
    "                 shell=True)  # nosec",                                 # 13 suppressed
    "eval('1')  # nosec B602",                                               # 14 B307 reported
    P + "  # just a comment",                                                # 15 reported
    "assert eval('1')  # nosec B101",                                        # 16 B101 suppressed
    P,                                                                       # 17 reported
)
check("inline", src, [(1, {"B404"}), (2, ALL), (3, ALL), (4, {"B602"}), (5, {"B602", "B607"}), (6, {"B602", "B607"}),
                      (7, {"B602"}), (8, {"B607"}), (10, {"B607"}), (range(12, 14), ALL), (16, {"B101"})],
      metrics=(6, 10),
      need=[(1, "B404"), (2, "B602"), (4, "B607"), (9, "B602"), (11, "B602"), (13, "B602"), (14, "B307"), (16, "B307"), (17, "B602")])
finish("R28: existing inline '# nosec' / '# nosec B602,B607' / '# nosec: name' comments must keep working exactly as before (findings and nosec/skipped_tests metrics)")
PYEOF
