#!/bin/bash
# Build the Go probe driver against the working tree in /app (go.mod replace). Output: $GUARD_SHARED/gp
set -u
D="$GUARD_SHARED/gpsrc"
rm -rf "$D"; mkdir -p "$D"
cp /guard/probes/gp/main.go "$D/main.go"
cat > "$D/go.mod" <<'GOMOD'
module guardprobe

go 1.13

require github.com/d5/tengo/v2 v2.0.0

replace github.com/d5/tengo/v2 => /app
GOMOD
cd "$D"
export GOFLAGS=-mod=mod GOPROXY=off GOSUMDB=off CGO_ENABLED=0
if go build -o "$GUARD_SHARED/gp" . > "$GUARD_SHARED/build.log" 2>&1; then
  rm -f "$GUARD_SHARED/build_failed"
else
  touch "$GUARD_SHARED/build_failed"
fi
exit 0
