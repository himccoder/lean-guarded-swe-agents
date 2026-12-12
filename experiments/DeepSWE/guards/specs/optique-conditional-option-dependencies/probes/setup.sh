#!/bin/bash
# Build @optique/core into $GUARD_SHARED/dist (repo untouched).
cd /app/packages/core || exit 2
npx tsdown --out-dir "$GUARD_SHARED/dist" > "$GUARD_SHARED/build.log" 2>&1
echo $? > "$GUARD_SHARED/build.status"
exit 0
