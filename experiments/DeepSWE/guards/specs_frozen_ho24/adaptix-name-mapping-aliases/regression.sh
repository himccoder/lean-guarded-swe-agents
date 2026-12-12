#!/bin/bash
# Runs the repo's whole existing pytest suite (tests/, ~10 s) and writes the node IDs of passing tests to $1.
OUT=${1:?usage: regression.sh <out_file>}
cd /app 2>/dev/null || exit 2
XML=$(mktemp -d)/junit.xml
python -m pytest -q -p no:cacheprovider tests --junitxml="$XML" -o junit_family=xunit1 >/dev/null 2>&1
if [ ! -s "$XML" ]; then echo "pytest produced no junit report"; exit 2; fi
python - "$XML" "$OUT" <<'PY'
import sys
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = []
for tc in root.iter("testcase"):
    if any(child.tag in ("failure", "error", "skipped") for child in tc):
        continue
    ids.append(f"{tc.get('classname', '')}::{tc.get('name', '')}")
with open(sys.argv[2], "w") as fh:
    fh.write("\n".join(sorted(set(ids))) + ("\n" if ids else ""))
print(f"{len(ids)} passing tests recorded")
PY
[ -s "$OUT" ] || exit 2
exit 0
