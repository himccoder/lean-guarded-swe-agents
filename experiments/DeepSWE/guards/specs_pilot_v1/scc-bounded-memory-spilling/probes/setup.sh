#!/bin/bash
# Build the scc binary from the repository under test into $GUARD_SHARED (the repo itself is not touched).
set -u
mkdir -p "$GUARD_SHARED"
cd /app || exit 2
if ! go build -o "$GUARD_SHARED/scc" . > "$GUARD_SHARED/build.log" 2>&1; then
  echo "go build failed:"; tail -20 "$GUARD_SHARED/build.log"
  rm -f "$GUARD_SHARED/scc"
  exit 1
fi
echo "built $GUARD_SHARED/scc"
