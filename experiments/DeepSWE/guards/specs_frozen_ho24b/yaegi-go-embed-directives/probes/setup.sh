#!/bin/bash
# Build the guard harness (a tiny program embedding the repo's interp + stdlib) into $GUARD_SHARED.
# A build failure is recorded in $GUARD_SHARED/build.log and reported by R0; other probes then exit 2.
mkdir -p "$GUARD_SHARED/h"
cp /guard/probes/harness/main.go "$GUARD_SHARED/h/main.go"
cat > "$GUARD_SHARED/h/go.mod" <<'MOD'
module guardharness

go 1.21

require github.com/traefik/yaegi v0.0.0

replace github.com/traefik/yaegi => /app
MOD
cd "$GUARD_SHARED/h" || exit 0
export GOFLAGS=-mod=mod GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local
if ! go build -o "$GUARD_SHARED/harness" . >"$GUARD_SHARED/build.log" 2>&1; then
  rm -f "$GUARD_SHARED/harness"
fi
exit 0
