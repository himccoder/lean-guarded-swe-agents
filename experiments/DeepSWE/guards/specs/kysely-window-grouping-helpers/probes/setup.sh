#!/bin/bash
# Bundle the (possibly modified) library source once into $GUARD_SHARED (runtime only, no type check).
mkdir -p "$GUARD_SHARED"
cd /app
/app/node_modules/.bin/esbuild /app/src/index.ts --bundle --platform=node --format=cjs \
  --outfile="$GUARD_SHARED/kysely.cjs" --log-level=error >"$GUARD_SHARED/esbuild.log" 2>&1 || true
exit 0
