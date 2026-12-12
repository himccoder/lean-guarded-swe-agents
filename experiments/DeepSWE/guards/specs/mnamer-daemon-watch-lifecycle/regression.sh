#!/bin/bash
# Runs existing offline tests (local + e2e); network tests excluded (no network in the sandbox).
out="$1"
cd /app || exit 2
rm -f "$GUARD_TMP/junit.xml"
python -m pytest tests/local tests/e2e -q -p no:cacheprovider -o addopts= --tb=no -m "not network" \
  --junitxml="$GUARD_TMP/junit.xml" >/dev/null 2>&1
[ -s "$GUARD_TMP/junit.xml" ] || exit 2
python - "$GUARD_TMP/junit.xml" "$out" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = []
for tc in root.iter("testcase"):
    if any(c.tag in ("failure", "error", "skipped") for c in tc):
        continue
    ids.append(f"{tc.get('classname')}::{tc.get('name')}")
open(sys.argv[2], "w").write("\n".join(sorted(ids)) + "\n")
PY
exit 0
