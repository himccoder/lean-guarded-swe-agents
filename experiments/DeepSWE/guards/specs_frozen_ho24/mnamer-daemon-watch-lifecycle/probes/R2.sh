#!/bin/bash
# start is non-blocking, state initialised promptly, status running/not running, stop idempotent
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
S="$W/state.json"
mn --daemon stop --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "--daemon stop when nothing is running must exit 0 (idempotent); observed exit $LASTRC: $LASTOUT"
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) ;; *) fail "--daemon status before any start should say 'not running'; observed: $LASTOUT";; esac
t0=$(date +%s)
mn --daemon start --watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$S" --stability-interval-ms 50 --stability-checks 2
t1=$(date +%s)
[ "$LASTRC" = 0 ] || fail "ran: --daemon start --watch <dir> --movie-directory <dir> --daemon-state <path>; expected exit 0, observed $LASTRC (or it did not return within 120s)" "output: $LASTOUT"
[ $((t1-t0)) -lt 60 ] || fail "--daemon start must return promptly (non-blocking); it took $((t1-t0))s"
for i in $(seq 1 20); do [ -s "$S" ] && break; sleep 0.5; done
[ -s "$S" ] || fail "after --daemon start returned, the --daemon-state file should exist and be non-empty; $S is missing/empty"
python - "$S" <<'PY' || fail "the state file after --daemon start must be non-empty valid JSON"
import json,sys
d=json.load(open(sys.argv[1]))
assert d not in ({}, [], None, "")
PY
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) fail "after --daemon start, status should be 'running'; observed: $LASTOUT";; *running*) ;; *) fail "after --daemon start, status should say 'running'; observed: $LASTOUT";; esac
mn --daemon stop --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "--daemon stop of a running daemon must exit 0; observed $LASTRC: $LASTOUT"
mn --daemon status --daemon-state "$S"
case "$LASTOUT" in *"not running"*) ;; *) fail "after --daemon stop, status should say 'not running'; observed: $LASTOUT";; esac
mn --daemon stop --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "second --daemon stop must also exit 0 (idempotent); observed $LASTRC: $LASTOUT"
exit 0
