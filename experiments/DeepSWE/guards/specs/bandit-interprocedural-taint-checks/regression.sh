#!/bin/bash
# Runs the repo's existing test suite (unit + functional) and writes IDs of passing tests.
out="$1"
cd /app || exit 2
J="${GUARD_TMP:-/tmp}/junit_reg.xml"
python -m pytest tests -q --no-header -p no:cacheprovider -o addopts="" --junitxml="$J" -q >"${GUARD_TMP:-/tmp}/reg.log" 2>&1
[ -s "$J" ] || { tail -20 "${GUARD_TMP:-/tmp}/reg.log"; exit 2; }
python - "$J" "$out" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = []
for tc in root.iter("testcase"):
    if any(c.tag in ("failure", "error", "skipped") for c in tc):
        continue
    ids.append("%s::%s" % (tc.get("classname"), tc.get("name")))
open(sys.argv[2], "w").write("\n".join(sorted(set(ids))) + "\n")
PY
exit 0
