#!/bin/bash
# Runs the repo's whole existing Go test suite (root package + processor + cmd/badges) and writes one ID per
# passing test ("<package>::<TestName>", subtests included) to $1.
# Exit 0 when the suite ran (even with failures), 2 when it could not run at all.
set -u
OUT=${1:?usage: regression.sh <out_file>}
cd /app || exit 2
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
: > "$OUT"
go test -json -count=1 -timeout 15m ./... > "$W/test.json" 2> "$W/test.err"
rc=$?
if ! grep -q '"Action"' "$W/test.json"; then
  echo "go test produced no JSON events (rc=$rc)"; tail -20 "$W/test.err"; exit 2
fi
jq -r 'select(.Action=="pass" and .Test != null) | "\(.Package)::\(.Test)"' "$W/test.json" 2>/dev/null \
  | sort -u > "$OUT" || { echo "could not parse go test JSON"; exit 2; }
echo "go test rc=$rc; passing tests: $(wc -l < "$OUT")"
jq -r 'select(.Action=="fail" and .Test != null) | "FAIL \(.Package)::\(.Test)"' "$W/test.json" 2>/dev/null | sort -u | head -20
exit 0
