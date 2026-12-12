#!/bin/bash
. /guard/probes/lib.sh
# part A: StrictMode() compiles without any build tag and does not break a clean grammar
zg_go R11 R11a ""
if [ "$ZG_RC" = 3 ]; then echo "StrictMode() must exist without build tags; the probe did not compile:"; echo "$ZG_OUT" | grep -E '\.go:[0-9]+' | head -n 3; exit 1; fi
[ "$ZG_RC" = 1 ] && { zg_report 1; }
# part B: with the analyze tag, conflicts make Build fail
zg_gate tag
zg_go R11 R11b analyze
zg_report 2
