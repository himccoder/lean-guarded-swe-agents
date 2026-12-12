#!/bin/bash
# usage: run.sh <py file in /guard/probes>
[ -d "$GUARD_SHARED/site" ] || { echo "setup missing"; exit 2; }
cd "$GUARD_TMP"
exec python /guard/probes/"$1"
