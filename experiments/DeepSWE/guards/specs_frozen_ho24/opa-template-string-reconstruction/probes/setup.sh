#!/bin/bash
# Build the opa CLI and a tiny rego.Partial driver (probes/partial.go) into $GUARD_SHARED, outside the repo.
set -u
cd /app || exit 2
export GOFLAGS="-buildvcs=false" GOPROXY=off GOTOOLCHAIN=local GOCACHE="$GUARD_SHARED/gocache"
rm -f "$GUARD_SHARED/opa" "$GUARD_SHARED/partialgo"
if go build -o "$GUARD_SHARED/opa" . ; then echo "built opa"; else echo "go build . FAILED"; exit 1; fi
D=/app/zz_guard_partialgo
trap 'rm -rf "$D"' EXIT
mkdir -p "$D" && cp /guard/probes/partial.go "$D/main.go"
if go build -o "$GUARD_SHARED/partialgo" ./zz_guard_partialgo; then echo "built partialgo"; else echo "partialgo build FAILED (probe driver)"; fi
exit 0
