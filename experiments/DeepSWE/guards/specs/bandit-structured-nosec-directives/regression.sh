#!/bin/bash
# Runs bandit's whole existing test suite (tests/unit + tests/functional, ~275 tests, ~1 min under emulation)
# through subunit -> JUnit XML and writes one "module.Class::test" ID per passing test to $1.
OUT="${1:?usage: regression.sh <out_file>}"
export PYTHONDONTWRITEBYTECODE=1
cd /app || exit 2
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
python3 -m subunit.run discover -t ./ ./tests > "$W/run.subunit" 2> "$W/run.err"
if [ ! -s "$W/run.subunit" ]; then
  echo "regression: no subunit output"; tail -20 "$W/run.err"; exit 2
fi
subunit2junitxml --no-passthrough < "$W/run.subunit" > "$W/run.xml" 2>> "$W/run.err"
python3 - "$W/run.xml" "$OUT" <<'PYEOF'
import sys
import xml.etree.ElementTree as ET
try:
    root = ET.parse(sys.argv[1]).getroot()
except Exception as e:
    print(f"regression: cannot parse junit xml: {e}")
    sys.exit(2)
ids, total = [], 0
for tc in root.iter("testcase"):
    total += 1
    if any(ch.tag in ("failure", "error", "skipped") for ch in tc):
        continue
    ids.append(f"{tc.get('classname')}::{tc.get('name')}")
with open(sys.argv[2], "w") as f:
    f.write("\n".join(sorted(set(ids))) + ("\n" if ids else ""))
print(f"regression: {len(ids)}/{total} tests passed")
sys.exit(0 if total else 2)
PYEOF
