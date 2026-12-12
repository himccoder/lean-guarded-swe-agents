#!/bin/bash
# Build the go-critic CLI from the current working tree into $GUARD_SHARED.
cd /app || exit 2
export GOFLAGS=-mod=mod GOTOOLCHAIN=local GOPROXY=off
go build -o "$GUARD_SHARED/gc" ./cmd/go-critic 2>"$GUARD_SHARED/build.err" || {
  # keep the build error for probes to report
  exit 0
}
exit 0
