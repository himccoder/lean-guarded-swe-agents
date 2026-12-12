#!/bin/bash
# Build the probe harness once into $GUARD_SHARED (probes rebuild it themselves if it is missing).
source /guard/probes/lib.sh
go version
if build_harness "$GUARD_SHARED/harness"; then
  cp "$GUARD_SHARED/harness/exprcheck" "$GUARD_SHARED/exprcheck"
  echo "harness built"
  exit 0
fi
cat "$GUARD_SHARED/harness/build.log"
exit 1
