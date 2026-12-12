#!/bin/bash
# Runs the repo's existing Go tests; writes IDs "<package>::<Test>" of passing tests to $1.
OUT="$1"
cd /app || exit 2
export GOFLAGS=-mod=mod GOPROXY=off CGO_ENABLED=0
LOG="${GUARD_TMP:-/tmp}/regression_go.json"
go test -json -count=1 ./... > "$LOG" 2>"$LOG.err"
if ! grep -q '"Action":"pass"' "$LOG"; then
  echo "no go test results" >&2; head -5 "$LOG.err" >&2; exit 2
fi
grep '"Action":"pass"' "$LOG" | grep '"Test":' \
  | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/\1::\2/' | sort -u > "$OUT"
[ -s "$OUT" ] || exit 2
exit 0
