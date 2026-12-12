#!/bin/bash
# Runs the repo's existing test suite (excluding nothing); writes ids of passing tests to $1
out="$1"
cd /app || exit 2
rm -f "$GUARD_TMP/junit.xml" 2>/dev/null
J="${GUARD_TMP:-/tmp}/junit_reg.xml"
python3 -m pytest tests -q -p no:cacheprovider --continue-on-collection-errors --junitxml="$J" -o junit_family=xunit1 --maxfail=100000 >/dev/null 2>&1
if [ ! -s "$J" ]; then echo "pytest produced no junit xml" >&2; exit 2; fi
python3 - "$J" "$out" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = []
for tc in root.iter("testcase"):
    if any(c.tag in ("failure", "error", "skipped") for c in tc):
        continue
    cls = (tc.get("classname") or "").replace(".", "/")
    # classname like tests.test_x or tests.test_x.TestC
    parts = (tc.get("classname") or "").split(".")
    mod = []
    rest = []
    for i, p in enumerate(parts):
        mod.append(p)
        if p.startswith("test_") :
            rest = parts[i+1:]
            break
    path = "/".join(mod) + ".py"
    ids.append(path + "::" + "::".join(rest + [tc.get("name")]))
open(sys.argv[2], "w").write("\n".join(sorted(set(ids))) + "\n")
PY
exit 0
