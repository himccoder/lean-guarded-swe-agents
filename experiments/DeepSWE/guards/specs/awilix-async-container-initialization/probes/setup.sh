#!/bin/bash
# Compile the working tree (src, excluding tests) with tsc into $GUARD_SHARED/lib. Type errors do not block emit.
mkdir -p "$GUARD_SHARED/lib"
cd /app
npx --no-install tsc -p tsconfig.build.json --outDir "$GUARD_SHARED/lib" --rootDir src \
  --declaration false --sourceMap false --noUnusedLocals false --incremental false --tsBuildInfoFile null \
  > "$GUARD_SHARED/build.log" 2>&1
echo "tsc exit $?" >> "$GUARD_SHARED/build.log"
cp src/load-module-native.js "$GUARD_SHARED/lib/load-module-native.js" 2>/dev/null
exit 0
