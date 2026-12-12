#!/bin/bash
# Existing Go tests of the packages the task touches. Writes passing test ids (pkg::Test).
out="$1"
tmp="${GUARD_TMP:-/tmp}"
cd /app || exit 2
export GOFLAGS=-mod=mod GOPROXY=off
go test -json -count=1 ./parser/... ./vm/... ./env/... ./ast/... ./core/... ./ > "$tmp/gotest.json" 2>"$tmp/gotest.err"
[ -s "$tmp/gotest.json" ] || { tail -5 "$tmp/gotest.err"; exit 2; }
grep -o '"Action":"pass","Package":"[^"]*","Test":"[^"]*"' "$tmp/gotest.json" | sed 's/.*"Package":"\([^"]*\)","Test":"\([^"]*\)"/\1::\2/' | sort -u > "$out"
exit 0
