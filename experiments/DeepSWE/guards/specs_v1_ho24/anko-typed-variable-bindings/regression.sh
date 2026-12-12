#!/bin/bash
# Runs the existing Go tests of the packages the change touches (parser, ast, env, vm) plus the top-level package.
out=$1
cd /app || exit 2
: > "$out"
go test -json -count=1 -timeout 800s ./parser/... ./ast/... ./env/... ./vm/... . > "${GUARD_TMP:-/tmp}/regr.json" 2>"${GUARD_TMP:-/tmp}/regr.err"
if ! grep -q '"Action":"pass"\|"Action":"fail"' "${GUARD_TMP:-/tmp}/regr.json"; then
  head -5 "${GUARD_TMP:-/tmp}/regr.err"; exit 2   # nothing ran (e.g. build failure)
fi
grep '"Action":"pass"' "${GUARD_TMP:-/tmp}/regr.json" | grep '"Test":' \
  | sed -E 's/.*"Package":"([^"]+)".*"Test":"([^"]+)".*/\1::\2/' | sort -u > "$out"
exit 0
