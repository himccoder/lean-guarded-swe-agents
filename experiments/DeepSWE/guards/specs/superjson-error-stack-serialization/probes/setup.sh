#!/bin/bash
# Build the working tree's src/ with tsc into $GUARD_SHARED/lib (outside the repo).
cd /app
mkdir -p "$GUARD_SHARED/lib"
ln -sfn /app/node_modules "$GUARD_SHARED/node_modules"
echo '{"type":"module"}' > "$GUARD_SHARED/lib/package.json"
npx tsc -p tsconfig.json --outDir "$GUARD_SHARED/lib" --declaration false --sourceMap false > "$GUARD_SHARED/tsc.log" 2>&1
echo $? > "$GUARD_SHARED/tsc.rc"
if [ -f "$GUARD_SHARED/lib/index.js" ]; then touch "$GUARD_SHARED/build_ok"; fi
exit 0
