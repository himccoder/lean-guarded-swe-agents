#!/bin/bash
. /guard/probes/lib.sh
if [ -f "$GUARD_SHARED/build.rc" ] && [ "$(cat "$GUARD_SHARED/build.rc")" != "0" ]; then
  echo "the working tree does not type-check/build (tsc --noEmit -p ts/publish.tsconfig.json):"
  head -c 900 "$GUARD_SHARED/build.txt" | head -6
  exit 1
fi
run_ts_probe /guard/probes/R0.test.ts
exit $?
