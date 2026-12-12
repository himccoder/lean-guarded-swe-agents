#!/bin/bash
node /guard/probes/R7.mjs 2>"${GUARD_TMP:-/tmp}/R7.err"
rc=$?
if [ $rc -ne 0 ] && [ $rc -ne 1 ]; then echo "probe crashed:"; head -c 600 "${GUARD_TMP:-/tmp}/R7.err"; exit 2; fi
exit $rc
