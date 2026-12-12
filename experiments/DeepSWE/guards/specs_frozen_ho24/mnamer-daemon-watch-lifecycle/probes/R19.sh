#!/bin/bash
# a file whose size changes during the stability checks is skipped; stable files in the same run are moved
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
echo stable > "$W/in/Stable.mkv"
echo start > "$W/in/Growing.mkv"
( for i in $(seq 1 600); do echo more >> "$W/in/Growing.mkv"; sleep 0.05; done ) &
WP=$!
sleep 0.5
mn --daemon-run-once --watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$W/state.json" --stability-interval-ms 400 --stability-checks 3
rc=$LASTRC; out=$LASTOUT
sz_in=$([ -e "$W/in/Growing.mkv" ] && echo in || echo gone)
kill $WP 2>/dev/null; wait $WP 2>/dev/null
[ "$rc" = 0 ] || fail "--daemon-run-once --stability-interval-ms 400 --stability-checks 3 exited $rc: $out"
[ "$sz_in" = in ] && [ ! -e "$W/out/Growing.mkv" ] || fail "Growing.mkv was still being written (size changing between the 3 stability checks, 400ms apart) but was moved; it must be skipped"
[ -f "$W/out/Stable.mkv" ] || fail "Stable.mkv (size unchanged during checks) should have been moved in the same run but was not; output: $out"
exit 0
