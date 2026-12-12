#!/bin/bash
# destination already exists: never overwrite (unique name or skip)
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out"
echo OLDCONTENT > "$W/out/Dup.mkv"
echo NEWCONTENT > "$W/in/Dup.mkv"
echo FRESH > "$W/in/Other.mkv"
mn --daemon-run-once --watch "$W/in" --movie-directory "$W/out" --batch --daemon-state "$W/state.json" --stability-interval-ms 20 --stability-checks 2
[ "$LASTRC" = 0 ] || fail "--daemon-run-once with a colliding destination exited $LASTRC (expected 0): $LASTOUT"
[ "$(cat "$W/out/Dup.mkv")" = OLDCONTENT ] || fail "existing out/Dup.mkv was overwritten (content now: $(head -c 40 "$W/out/Dup.mkv")); an existing destination must never be overwritten"
if [ -e "$W/in/Dup.mkv" ]; then
  [ "$(cat "$W/in/Dup.mkv")" = NEWCONTENT ] || fail "skipped source in/Dup.mkv lost its content"
else
  grep -rl NEWCONTENT "$W/out" >/dev/null || fail "source in/Dup.mkv disappeared but its content is not present anywhere in the movie directory (data lost)"
fi
[ -f "$W/out/Other.mkv" ] || fail "other file Other.mkv was not moved in the same run"
exit 0
