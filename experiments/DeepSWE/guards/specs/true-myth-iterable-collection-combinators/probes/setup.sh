#!/bin/bash
# Records whether the working tree type-checks/builds (src only, no emit). R0 reports the result.
mkdir -p "$GUARD_SHARED"
cd /app
timeout 280 node_modules/.bin/tsc --noEmit --project ts/publish.tsconfig.json > "$GUARD_SHARED/build.txt" 2>&1
echo $? > "$GUARD_SHARED/build.rc"
exit 0
