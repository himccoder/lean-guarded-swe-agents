#!/bin/bash
# Existing @optique/core test suite (node:test). Needs packages/core/dist (gitignored) built first.
OUT="$1"
cd /app/packages/core || exit 2
npx tsdown > "$GUARD_TMP/build.log" 2>&1 || { tail -5 "$GUARD_TMP/build.log"; exit 2; }
timeout 800 node --experimental-transform-types --test --test-reporter=junit --test-reporter-destination="$GUARD_TMP/junit.xml" > "$GUARD_TMP/test.log" 2>&1
[ -s "$GUARD_TMP/junit.xml" ] || { tail -5 "$GUARD_TMP/test.log"; exit 2; }
node /guard/probes/junit_ids.mjs "$GUARD_TMP/junit.xml" "$OUT" || exit 2
exit 0
