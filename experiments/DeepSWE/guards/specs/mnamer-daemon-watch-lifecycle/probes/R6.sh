#!/bin/bash
# restart: if not running just start; if running stop then start
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
S="$W/state.json"
A=(--watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$S" --stability-interval-ms 50 --stability-checks 2)
mn --daemon restart "${A[@]}"
[ "$LASTRC" = 0 ] || fail "--daemon restart while not running should just start it and exit 0; observed exit $LASTRC: $LASTOUT"
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) fail "after --daemon restart from stopped, status should be 'running'; observed: $LASTOUT";; *running*) ;; *) fail "status after restart-from-stopped should say 'running'; observed: $LASTOUT";; esac
mn --daemon restart "${A[@]}"
[ "$LASTRC" = 0 ] || fail "--daemon restart while running should exit 0; observed exit $LASTRC: $LASTOUT"
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) fail "after --daemon restart while running, status should still be 'running'; observed: $LASTOUT";; *running*) ;; *) fail "status after restart-while-running should say 'running'; observed: $LASTOUT";; esac
mn --daemon stop --daemon-state "$S"
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) ;; *) fail "after restart then stop, a single stop must leave the daemon 'not running' (restart must not leave a second daemon); observed: $LASTOUT";; esac
exit 0
