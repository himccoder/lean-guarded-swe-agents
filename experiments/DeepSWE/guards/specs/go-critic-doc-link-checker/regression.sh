#!/bin/bash
# Runs existing Go tests of the checkers, linter and cmd packages; writes IDs of passing tests.
out=$1
cd /app || exit 2
export GOFLAGS=-mod=mod GOTOOLCHAIN=local GOPROXY=off
go test -json -count=1 ./checkers/... ./linter/... ./cmd/... > "$GUARD_TMP/gotest.json" 2>"$GUARD_TMP/gotest.err"
if ! grep -q '"Action":"pass"' "$GUARD_TMP/gotest.json"; then exit 2; fi
grep '"Action":"pass"' "$GUARD_TMP/gotest.json" | grep '"Test":' \
  | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/\1::\2/' | sort -u > "$out"
[ -s "$out" ] || exit 2
exit 0
