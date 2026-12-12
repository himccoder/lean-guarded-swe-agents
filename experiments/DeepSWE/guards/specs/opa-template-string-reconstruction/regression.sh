#!/bin/bash
# Runs existing Go tests in the areas this change touches (ast, format, rego, topdown, cmd eval) and writes
# `<package>::<Test[/subtest]>` for each passing test to $1.
set -u
OUT=${1:?usage: regression.sh <out_file>}
cd /app || exit 2
export GOFLAGS="-buildvcs=false" GOPROXY=off GOTOOLCHAIN=local
J=$(mktemp)
go test -count=1 -json ./v1/ast/... ./v1/format/... ./v1/rego/... ./v1/topdown/ ./cmd/ > "$J" 2> "$J.err"
rc=$?
if ! grep -q '"Action":"\(pass\|fail\)"' "$J"; then
  echo "go test produced no results (exit $rc):"; head -c 2000 "$J.err"; head -c 2000 "$J"; exit 2
fi
jq -R -r 'fromjson? | select(.Action == "pass" and .Test != null) | "\(.Package)::\(.Test)"' "$J" | sort -u > "$OUT"
echo "go test exit $rc; $(wc -l < "$OUT") passing tests recorded"
grep '"Action":"fail"' "$J" | jq -R -r 'fromjson? | select(.Test != null) | "FAIL \(.Package)::\(.Test)"' | head -20
grep '"Action":"fail"' "$J" | jq -R -r 'fromjson? | select(.Test == null) | "FAIL package \(.Package)"' | head -20
exit 0
