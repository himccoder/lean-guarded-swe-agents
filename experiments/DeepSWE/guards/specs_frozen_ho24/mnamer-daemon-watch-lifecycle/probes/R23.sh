#!/bin/bash
# logs prints exactly "no logs available" when log missing/empty/state path is a directory; directory state path -> status/stop
. /guard/probes/lib.sh
S="$W/state.json"
exact() { # exact 'description'
  [ "$(printf '%s' "$LASTOUT" | sed 's/[[:space:]]*$//;s/^[[:space:]]*//')" = "no logs available" ] || fail "--daemon logs ($1): expected exactly the output 'no logs available', observed: $(echo "$LASTOUT" | head -c 200)"
}
mn --daemon logs --daemon-state "$S"; exact "log file does not exist"
mn --daemon logs --lines 5 --daemon-state "$S"; exact "log file does not exist, with --lines"
: > "$S.log"
mn --daemon logs --daemon-state "$S"; exact "log file exists but is empty"
mkdir -p "$W/statedir"
mn --daemon logs --daemon-state "$W/statedir"; exact "state path is a directory"
mn --daemon status --daemon-state "$W/statedir"
case "$LASTOUT" in *"not running"*) ;; *) fail "--daemon status with a directory as --daemon-state: expected 'not running', observed: $LASTOUT";; esac
mn --daemon stop --daemon-state "$W/statedir"
[ "$LASTRC" = 0 ] || fail "--daemon stop with a directory as --daemon-state must exit 0 (idempotent); observed $LASTRC: $LASTOUT"
exit 0
