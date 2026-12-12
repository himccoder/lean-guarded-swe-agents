#!/bin/bash
# cached report == uncached report for several option combos, including after edits that add/remove cross-file usages
exec python -I -c '
import sys, os, pathlib, shutil
sys.path.insert(0, "/guard/probes")
from lib import *
root = tmp() / "r6"; write(root, FLAT); cd = tmp() / "r6_cache"
OPTS = [[], ["--min-confidence", "80"], ["--sort-by-size"], ["--make-whitelist"], ["--min-confidence", "60", "--sort-by-size"]]
def check(stage):
    for o in OPTS:
        base = cli(root, [*o, "."])
        r = cli(root, ["--cache", "--cache-dir=%s" % cd, *o, "."])
        if "unrecognized arguments" in r.stderr:
            fail("--cache is not accepted by the CLI: " + r.stderr.strip().splitlines()[-1])
        if r.returncode != base.returncode or r.stdout != base.stdout:
            fail("[%s] `vulture --cache --cache-dir=DIR %s .` must print the same report and exit code as without --cache" % (stage, " ".join(o)),
                 "expected exit %s stdout %r" % (base.returncode, base.stdout[:300]), "observed exit %s stdout %r" % (r.returncode, r.stdout[:300]))
check("cold cache"); check("warm cache")
# remove the only use of b.helper from a.py (a.py changes, b.py does not): helper must become reported
bump(root / "a.py", "def used_a():\n    return 1\n\nused_a()\n")
check("a.py no longer uses b.helper")
# add a use of d.dead_d from a changed file
bump(root / "a.py", "import d\n\ndef used_a():\n    return d.dead_d()\n\nused_a()\n")
check("a.py now uses dead_d")
# change a definition in an unchanged-importer scenario: rename base() in c.py, b.py still calls it
bump(root / "c.py", "def base2():\n    return 1\n\ndef dead_c():\n    pass\n")
check("c.py renamed base")
sys.exit(0)
'
