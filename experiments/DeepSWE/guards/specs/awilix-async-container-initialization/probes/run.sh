#!/bin/bash
# usage: run.sh <probe.js>   (sourced by R*.sh wrappers)
export NODE_PATH=/app/node_modules
if [ ! -f "$GUARD_SHARED/lib/awilix.js" ]; then
  echo "build failed: $GUARD_SHARED/lib/awilix.js missing"; tail -n 5 "$GUARD_SHARED/build.log" 2>/dev/null
  [ "${GUARD_R0:-}" = 1 ] && exit 1
  exit 2
fi
exec timeout 120 node "/guard/probes/$1"
