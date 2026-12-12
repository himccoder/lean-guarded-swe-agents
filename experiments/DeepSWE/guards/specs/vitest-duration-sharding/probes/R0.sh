#!/bin/bash
# a working tree that does not build is R0's to report
source /guard/probes/build.sh || { echo "the vitest packages do not build (pnpm build of ./packages/**):"; grep -i -m3 -A2 "error" $GUARD_TMP/build.log | head -5; exit 1; }
exec bash /guard/probes/run_ts.sh R0
