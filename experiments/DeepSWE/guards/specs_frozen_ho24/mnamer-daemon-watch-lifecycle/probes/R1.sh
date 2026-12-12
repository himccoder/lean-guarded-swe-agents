#!/bin/bash
# --daemon start with no watch (no --watch, no positional, no config) must exit 2 (not 1, not 0)
. /guard/probes/lib.sh
mn --daemon start --daemon-state "$W/state.json" --batch
[ "$LASTRC" = 2 ] || fail "ran: mnamer --daemon start --daemon-state <path> --batch (no watch paths)" "expected exit code 2, observed $LASTRC" "output: $LASTOUT"
mn --daemon restart --daemon-state "$W/state2.json"
[ "$LASTRC" = 2 ] || fail "ran: mnamer --daemon restart --daemon-state <path> (no watch paths)" "expected exit code 2 (restart ends in start), observed $LASTRC" "output: $LASTOUT"
mn --daemon status --daemon-state "$W/state.json"
case "$LASTOUT" in *"not running"*) ;; *) fail "after a refused start, --daemon status should report 'not running'; observed: $LASTOUT";; esac
exit 0
