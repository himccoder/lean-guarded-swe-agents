#!/bin/bash
# usage: regression.sh <out_file>
cd /app || exit 2
export NODE_ENV=development CI=1
node /guard/probes/regression.mjs "$1" >"${GUARD_TMP:-/tmp}/reg.log" 2>&1 < /dev/null
rc=$?
tail -3 "${GUARD_TMP:-/tmp}/reg.log"
[ -s "$1" ] || exit 2
exit 0
