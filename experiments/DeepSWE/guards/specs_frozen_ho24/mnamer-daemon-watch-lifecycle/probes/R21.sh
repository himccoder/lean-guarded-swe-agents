#!/bin/bash
# run-once state + log: state created even with no files, non-empty JSON w/ updated_epoch, content changes across runs,
# default state path daemon-state.json (cwd), log = state+".log" gets a line per cycle, `logs` and `--lines N`
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out" "$W/cwd"
S="$W/state.json"; L="$S.log"
A=(--daemon-run-once --watch "$W/in" --movie-directory "$W/out" --batch --stability-interval-ms 20 --stability-checks 2)
mn "${A[@]}" --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "--daemon-run-once on an empty watch dir exited $LASTRC (expected 0): $LASTOUT"
[ -s "$S" ] || fail "--daemon-run-once with no files to process must still create the --daemon-state file; $S missing/empty"
python - "$S" <<'PY' || fail "state file after run-once must be a non-empty JSON object containing key updated_epoch"
import json,sys
d=json.load(open(sys.argv[1])); assert isinstance(d,dict) and "updated_epoch" in d
PY
[ -s "$L" ] || fail "--daemon-run-once must append a log line per cycle to <state path>.log ($L); it is missing/empty"
n1=$(wc -l < "$L"); [ "$n1" -ge 1 ] || fail "log file has no complete line after one cycle"
cp "$S" "$W/state.after1"
sleep 2.2
mn "${A[@]}" --daemon-state "$S"
cmp -s "$S" "$W/state.after1" && fail "state file content must change across run-once cycles (even with no files processed); it is byte-identical after a second run 2s later"
n2=$(wc -l < "$L"); [ "$n2" -gt "$n1" ] || fail "second run-once cycle should append another log line; line count stayed $n1 -> $n2"
mn "${A[@]}" --daemon-state "$S"
n3=$(wc -l < "$L"); [ "$n3" -ge 3 ] || fail "after 3 run-once cycles the log should have >=3 lines, has $n3"
mn --daemon logs --daemon-state "$S"
[ "$LASTRC" = 0 ] || fail "--daemon logs exited $LASTRC"
python - "$L" "$LASTOUT" <<'PY' || fail "--daemon logs (no --lines) must return all log lines; log has $n3 lines, output was: $(echo "$LASTOUT" | head -c 300)"
import sys
log=[l for l in open(sys.argv[1]).read().splitlines() if l.strip()]
out=sys.argv[2]
assert len([l for l in out.splitlines() if l.strip()])>=len(log), "fewer lines"
assert all(l.strip() in out for l in log), "missing line"
PY
mn --daemon logs --lines 1 --daemon-state "$S"
python - "$L" "$LASTOUT" <<'PY' || fail "--daemon logs --lines 1 must return only the last log line; expected just: $(tail -n1 "$L"), observed: $(echo "$LASTOUT" | head -c 300)"
import sys
log=[l for l in open(sys.argv[1]).read().splitlines() if l.strip()]
out=[l for l in sys.argv[2].splitlines() if l.strip()]
assert len(out)==1 and log[-1].strip() in out[0], out
PY
mn --daemon logs --lines 2 --daemon-state "$S"
python - "$L" "$LASTOUT" <<'PY' || fail "--daemon logs --lines 2 must return exactly the last 2 log lines; observed: $(echo "$LASTOUT" | head -c 300)"
import sys
log=[l for l in open(sys.argv[1]).read().splitlines() if l.strip()]
out=[l for l in sys.argv[2].splitlines() if l.strip()]
assert len(out)==2 and log[-1].strip() in out[1] and log[-2].strip() in out[0], out
PY
# default state path: daemon-state.json in the current directory
(cd "$W/cwd" && timeout 120 python -m mnamer --daemon-run-once --watch "$W/in" --movie-directory "$W/out" --batch --stability-interval-ms 20 --stability-checks 2 >/dev/null 2>&1 </dev/null)
[ -s "$W/cwd/daemon-state.json" ] || fail "without --daemon-state, run-once should create daemon-state.json in the current directory; not found"
exit 0
