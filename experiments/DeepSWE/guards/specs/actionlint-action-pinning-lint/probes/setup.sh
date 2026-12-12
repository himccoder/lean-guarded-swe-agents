#!/bin/bash
# Build the actionlint CLI from the current repo state into $GUARD_SHARED (outside the repo).
set -u
cd /app || exit 2
export GOFLAGS="-buildvcs=false" GOPROXY=off GOTOOLCHAIN=local
rm -f "$GUARD_SHARED/actionlint"
if go build -o "$GUARD_SHARED/actionlint" ./cmd/actionlint; then
  echo "built $GUARD_SHARED/actionlint"
else
  echo "go build ./cmd/actionlint FAILED"
  exit 1
fi
