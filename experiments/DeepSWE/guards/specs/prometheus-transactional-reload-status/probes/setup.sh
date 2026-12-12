#!/bin/bash
# Build the prometheus binary from the working tree into $GUARD_SHARED. go.mod/go.sum are restored afterwards
# (GOFLAGS=-mod=mod may rewrite them).
cd /app
cp go.mod "$GUARD_SHARED/go.mod.bak"; cp go.sum "$GUARD_SHARED/go.sum.bak"
rm -f "$GUARD_SHARED/build.err" "$GUARD_SHARED/prometheus"
if GOWORK=off go build -o "$GUARD_SHARED/prometheus" ./cmd/prometheus > "$GUARD_SHARED/build.log" 2>&1; then
  rm -f "$GUARD_SHARED/build.err"
else
  cp "$GUARD_SHARED/build.log" "$GUARD_SHARED/build.err"
fi
cp "$GUARD_SHARED/go.mod.bak" go.mod; cp "$GUARD_SHARED/go.sum.bak" go.sum
exit 0
