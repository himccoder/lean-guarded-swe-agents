#!/bin/bash
node /guard/probes/R1.mjs 2>"${GUARD_TMP:-/tmp}/R1.err"
rc=$?
if [ $rc -ne 0 ] && [ $rc -ne 1 ]; then echo "probe crashed:"; head -c 600 "${GUARD_TMP:-/tmp}/R1.err"; exit 2; fi
exit $rc
