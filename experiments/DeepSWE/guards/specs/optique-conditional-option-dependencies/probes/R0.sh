#!/bin/bash
if [ "$(cat "$GUARD_SHARED/build.status" 2>/dev/null)" != "0" ]; then
  echo "build of @optique/core failed (tsdown):"; tail -5 "$GUARD_SHARED/build.log" 2>/dev/null; exit 1
fi
cd /guard/probes && exec node r0.mjs
