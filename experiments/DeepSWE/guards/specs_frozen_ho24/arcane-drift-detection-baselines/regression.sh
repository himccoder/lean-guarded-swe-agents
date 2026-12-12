#!/bin/bash
# Runs the existing Go tests of the packages the task touches; writes "<pkg>::<Test>" for every passing test.
out="$1"
export PATH="$(go env GOPATH)/bin:$PATH"
cd /app/backend || exit 2
: > "$out"
timeout 1100 go test -json -count=1 ./internal/models/... ./internal/database/... ./internal/services/... ./internal/huma/... ./internal/bootstrap/... ./pkg/scheduler/... ./resources/... > "${GUARD_TMP:-/tmp}/reg.json" 2>"${GUARD_TMP:-/tmp}/reg.err"
if ! grep -q '"Action":"pass"' "${GUARD_TMP:-/tmp}/reg.json"; then
  echo "no passing tests recorded"; head -5 "${GUARD_TMP:-/tmp}/reg.err"; exit 2
fi
sed -n 's/.*"Action":"pass".*"Package":"\([^"]*\)","Test":"\([^"]*\)".*/\1::\2/p' "${GUARD_TMP:-/tmp}/reg.json" | sed 's#github.com/getarcaneapp/arcane/backend/##' | sort -u > "$out"
exit 0
