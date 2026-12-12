#!/bin/bash
# dry-run: one "src -> dst" line per would-move file on stdout; no moves; no state/log creation or update
. /guard/probes/lib.sh
mkdir -p "$W/in" "$W/out" "$W/in2"
echo 1 > "$W/in/One.mkv"; echo 2 > "$W/in/Two.mkv"; echo 3 > "$W/in2/Three.mkv"; echo 4 > "$W/in/skip.part"
A=(--daemon-run-once --dry-run --watch "$W/in" "$W/in2" --movie-directory "$W/out" --batch --stability-interval-ms 20 --stability-checks 2)
mn "${A[@]}" --daemon-state "$W/fresh.json"
[ "$LASTRC" = 0 ] || fail "--daemon-run-once --dry-run exited $LASTRC (expected 0): $LASTOUT"
python - "$LASTOUT" <<'PY' || fail "--daemon-run-once --dry-run with 3 movable files (+1 .part file) must print exactly one 'src -> dst' line per would-move file; observed: $(echo "$LASTOUT" | head -c 400)"
import sys
lines=[l for l in sys.argv[1].splitlines() if "->" in l]
assert len(lines)==3, lines
for n in ("One.mkv","Two.mkv","Three.mkv"):
    assert sum(n in l for l in lines)==1, (n, lines)
assert not any("skip.part" in l for l in lines)
PY
for f in One.mkv Two.mkv; do [ -f "$W/in/$f" ] || fail "dry-run moved $f; dry-run must not move any file"; done
[ -f "$W/in2/Three.mkv" ] || fail "dry-run moved Three.mkv; dry-run must not move any file"
[ -z "$(ls -A "$W/out")" ] || fail "dry-run created files in the movie directory: $(ls "$W/out")"
[ ! -e "$W/fresh.json" ] && [ ! -e "$W/fresh.json.log" ] || fail "dry-run must not create state or log files, but found: $(ls "$W" | grep fresh | tr '\n' ' ')"
# with an existing state/log (from a real cycle) they must stay byte-identical
mkdir -p "$W/in3"; mn --daemon-run-once --watch "$W/in3" --movie-directory "$W/out" --batch --stability-interval-ms 20 --stability-checks 2 --daemon-state "$W/old.json"
[ -s "$W/old.json" ] || exit 2
cp "$W/old.json" "$W/old.a"; cp "$W/old.json.log" "$W/old.log.a" 2>/dev/null
sleep 1.5
mn "${A[@]}" --daemon-state "$W/old.json"
cmp -s "$W/old.json" "$W/old.a" || fail "dry-run changed an existing state file; it must not update state"
if [ -e "$W/old.log.a" ]; then cmp -s "$W/old.json.log" "$W/old.log.a" || fail "dry-run appended to the log; it must not update the log"; fi
exit 0
