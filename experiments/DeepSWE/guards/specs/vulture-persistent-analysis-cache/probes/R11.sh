#!/bin/bash
# whitelist file changes invalidate affected modules: report stays equal to an uncached run
exec python -I -c '
import sys, os, pathlib
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r11"
write(root, {"mod.py": "def keepme():\n    pass\n\ndef dropme():\n    pass\n", "other.py": "def other_dead():\n    pass\n", "wl.py": "keepme\n"})
cd = tmp() / "r11_cache"
def check(stage):
    base = cli(root, ["."])
    r = cli(root, ["--cache", "--cache-dir=%s" % cd, "."])
    if "unrecognized arguments" in r.stderr:
        fail("--cache is not accepted by the CLI: " + r.stderr.strip().splitlines()[-1])
    if r.stdout != base.stdout or r.returncode != base.returncode:
        fail("[%s] cached run must report the same as an uncached run (whitelist file wl.py is scanned along with the code)" % stage, "expected: %r" % base.stdout[:300], "observed: %r" % r.stdout[:300])
    return base.stdout
o1 = check("cold")
check("warm")
bump(root / "wl.py", "keepme\ndropme\n")
o2 = check("whitelist now also covers dropme")
if "dropme" in o2:
    fail("after wl.py mentions dropme, it should no longer be reported (expected from an uncached run too)")
bump(root / "wl.py", "nothing_here\n")
o3 = check("whitelist entries removed")
if "keepme" not in o3:
    skip("fixture did not behave as expected")
sys.exit(0)
'
