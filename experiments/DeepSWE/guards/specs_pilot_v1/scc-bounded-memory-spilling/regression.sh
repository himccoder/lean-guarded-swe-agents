#!/bin/bash
# Run the repository's whole Go test suite (about 70 s under emulation) and write one ID per passing test
# ("<package>::<Test>[/<subtest>]") to $1.  Exit 0 if the suite ran (even with failures or build errors), 2 if
# go test could not run at all.
OUT=${1:?usage: regression.sh <out_file>}
J=$(mktemp)
cd /app || exit 2
go test -count=1 -json ./... > "$J" 2> "$J.err"
rc=$?
python3 -I - "$J" "$OUT" <<'PY'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
passed = set()
for line in open(src, errors="replace"):
    line = line.strip()
    if not line.startswith("{"):
        continue
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if ev.get("Action") == "pass" and ev.get("Test"):
        passed.add(f'{ev["Package"]}::{ev["Test"]}')
with open(dst, "w") as f:
    f.write("".join(p + "\n" for p in sorted(passed)))
print(f"{len(passed)} passing tests")
PY
n=$(wc -l < "$OUT")
echo "go test exit $rc"
grep -h '"Action":"fail"' "$J" | head -5
tail -5 "$J.err"
# A build failure of the code under test still counts as "ran" (every test is then a regression);
# only a run that produced no go test events at all could not run.
if ! grep -q '"Action"' "$J"; then echo "go test produced no events: could not run"; exit 2; fi
exit 0
