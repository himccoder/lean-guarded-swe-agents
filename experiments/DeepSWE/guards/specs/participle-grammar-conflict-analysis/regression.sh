#!/bin/bash
# Existing tests of the repo (no build tag): one ID per passing test.
out="$1"
cd /app || exit 2
: > "$out"
go test -json -count=1 -vet=off ./... 2>/dev/null | jq -r 'select(.Action=="pass" and .Test != null) | "\(.Package)::\(.Test)"' | sort -u > "$out"
[ -s "$out" ] || exit 2
exit 0
