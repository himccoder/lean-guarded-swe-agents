#!/bin/bash
node /guard/probes/R5.mjs 2>"${GUARD_TMP:-/tmp}/R5.err"
rc=$?
if [ $rc -ne 0 ] && [ $rc -ne 1 ]; then echo "probe crashed:"; head -c 600 "${GUARD_TMP:-/tmp}/R5.err"; exit 2; fi
exit $rc
