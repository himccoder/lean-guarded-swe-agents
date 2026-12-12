#!/bin/bash
# --daemon stats prints processed=N and last_epoch=N, exit 0; N reflects a run-once that moved 2 files
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
S="$W/state.json"
echo a > "$W/in/one.mkv"; echo b > "$W/in/two.mkv"
mn --daemon-run-once --watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$S" --stability-interval-ms 20 --stability-checks 2
[ "$LASTRC" = 0 ] || fail "ran --daemon-run-once with 2 stable files in the watch dir; expected exit 0, observed $LASTRC: $LASTOUT"
mn --daemon stats --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "--daemon stats must exit 0; observed $LASTRC: $LASTOUT"
python - "$LASTOUT" <<'PY' || fail "--daemon stats output must contain processed=<N> and last_epoch=<N>; after run-once moving 2 files expected processed=2; observed: $LASTOUT"
import re,sys
o=sys.argv[1]
m=re.search(r'processed=(\d+)',o); e=re.search(r'last_epoch=(\d+)',o)
assert m and e, o
assert int(m.group(1))==2, o
assert int(e.group(1))>1000000000, o
PY
exit 0
