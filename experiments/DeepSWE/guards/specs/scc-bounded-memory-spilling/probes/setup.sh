#!/bin/bash
# Build the scc binary from the repository under test (cwd /app) into $GUARD_SHARED/scc.
# Probes use only this binary (CLI interface named by the task). The build log is kept for probe messages.
set -u
mkdir -p "$GUARD_SHARED"
rm -f "$GUARD_SHARED/scc"
if (cd /app && go build -o "$GUARD_SHARED/scc" .) > "$GUARD_SHARED/build.log" 2>&1; then
  echo "built $GUARD_SHARED/scc"
  exit 0
fi
echo "go build failed:"; tail -20 "$GUARD_SHARED/build.log"
exit 1
