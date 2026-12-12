#!/bin/bash
# a started daemon processes files asynchronously (files placed before and after start are moved eventually)
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
S="$W/state.json"
echo before > "$W/in/Before.mkv"
mn --daemon start --watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$S" --stability-interval-ms 50 --stability-checks 2
[ "$LASTRC" = 0 ] || fail "--daemon start exited $LASTRC (expected 0, returning promptly): $LASTOUT"
echo after > "$W/in/After.mkv"
for i in $(seq 1 120); do [ -f "$W/out/Before.mkv" ] && [ -f "$W/out/After.mkv" ] && break; sleep 1; done
[ -f "$W/out/Before.mkv" ] || fail "daemon started with a stable file Before.mkv in the watch dir; it was not moved to the movie directory within 120s"
[ -f "$W/out/After.mkv" ] || fail "file After.mkv added after daemon start was not moved to the movie directory within 120s"
mn --daemon stats --daemon-state "$S"
python - "$LASTOUT" <<'PY' || fail "after the daemon moved 2 files, --daemon stats should show processed>=2; observed: $LASTOUT"
import re,sys
m=re.search(r'processed=(\d+)',sys.argv[1]); assert m and int(m.group(1))>=2
PY
exit 0
