#!/bin/bash
# Runs the repo's existing Go tests (all packages) and records passing tests as "<pkg>::<Test>".
out="$1"
cd /app || exit 2
export GOFLAGS=-mod=mod
unset GOFLAGS
go test -json -count=1 ./... > "$GUARD_TMP/gotest.json" 2>"$GUARD_TMP/gotest.err"
if ! grep -q '"Action":"pass"\|"Action":"fail"' "$GUARD_TMP/gotest.json"; then
  echo "go test produced no results"; tail -5 "$GUARD_TMP/gotest.err"; exit 2
fi
grep '"Action":"pass"' "$GUARD_TMP/gotest.json" | grep '"Test":"' \
  | sed -E 's/.*"Package":"([^"]*)","Test":"([^"]*)".*/\1::\2/' | sort -u > "$out"
exit 0
