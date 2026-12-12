#!/bin/bash
# Runs the repo's existing Go tests (all packages; ~1 min under emulation) and writes one ID per passing
# test (`<package>::<TestName[/subtest]>`) to $1. Tests under scripts/ that need the network fail on base;
# they are simply not recorded.
set -u
OUT=${1:?usage: regression.sh <out_file>}
cd /app || exit 2
export GOFLAGS="-buildvcs=false" GOPROXY=off GOTOOLCHAIN=local
J=$(mktemp)
go test -count=1 -json ./... > "$J" 2> "$J.err"
rc=$?
if ! grep -q '"Action":"\(pass\|fail\)"' "$J"; then
  echo "go test produced no results (exit $rc):"; head -c 2000 "$J.err"; head -c 2000 "$J"
  exit 2
fi
jq -R -r 'fromjson? | select(.Action == "pass" and .Test != null) | "\(.Package)::\(.Test)"' "$J" | sort -u > "$OUT"
echo "go test exit $rc; $(wc -l < "$OUT") passing tests recorded"
grep '"Action":"fail"' "$J" | jq -R -r 'fromjson? | select(.Test != null) | "FAIL \(.Package)::\(.Test)"' | head -20
# compile errors show up as package-level failures without tests
grep '"Action":"fail"' "$J" | jq -R -r 'fromjson? | select(.Test == null) | "FAIL package \(.Package)"' | head -20
exit 0
