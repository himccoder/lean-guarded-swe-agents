#!/bin/bash
# run-once: top-level scan, move keeping names, .part skipped (only as suffix), exclude patterns,
# --watch multi + positional + config combined, non-existent watch skipped, webhook non-fatal, new flags accepted
. /guard/probes/lib.sh
mkdir -p "$W/w1/sub" "$W/w2" "$W/w3" "$W/w4" "$W/m1" "$W/m2"
echo 1 > "$W/w1/Alpha.2020.mkv"; echo 2 > "$W/w1/skip.tmp"; echo 3 > "$W/w1/skip.partial"; echo 4 > "$W/w1/sub/nested.mkv"
echo 5 > "$W/w2/Beta.mkv"; echo 6 > "$W/w2/Gamma.mkv.part"; echo 7 > "$W/w2/my.part.movie.mkv"; echo 8 > "$W/w2/partial.mkv"
echo 9 > "$W/w3/Delta.mp4"
echo 10 > "$W/w4/Epsilon.mkv"
cat > "$W/cfg.json" <<JSON
{"watch":[{"path":"$W/w1","movie_directory":"$W/m1","exclude":["*.tmp","*.partial"]}]}
JSON
mn "$W/w4" --daemon-run-once --watch "$W/w2" "$W/w3" "$W/nonexistent-watch" --daemon-config "$W/cfg.json" \
   --movie-directory "$W/m2" --batch --daemon-state "$W/state.json" --stability-interval-ms 20 --stability-checks 2 \
   --batch-size 100 --notify-webhook "http://127.0.0.1:9/hook"
[ "$LASTRC" = 0 ] || fail "ran --daemon-run-once with a config watch entry + --watch w2 w3 <missing dir> + positional w4 + --notify-webhook (unreachable); expected exit 0, observed $LASTRC" "output: $LASTOUT"
chk_moved() { [ -f "$2/$1" ] && [ ! -e "$3/$1" ] || fail "expected '$1' moved from $3 to $2 (names kept) but it was not (src exists=$([ -e "$3/$1" ] && echo y || echo n), dst exists=$([ -e "$2/$1" ] && echo y || echo n))"; }
chk_stay() { [ -e "$2/$1" ] || fail "'$1' must NOT be moved ($3) but it is gone from $2"; }
chk_moved Alpha.2020.mkv "$W/m1" "$W/w1"
chk_moved Beta.mkv "$W/m2" "$W/w2"
chk_moved Delta.mp4 "$W/m2" "$W/w3"
chk_moved Epsilon.mkv "$W/m2" "$W/w4"
chk_moved my.part.movie.mkv "$W/m2" "$W/w2"
chk_moved partial.mkv "$W/m2" "$W/w2"
chk_stay Gamma.mkv.part "$W/w2" "files ending in .part are skipped"
chk_stay skip.tmp "$W/w1" "matches exclude pattern *.tmp"
chk_stay skip.partial "$W/w1" "matches exclude pattern *.partial"
chk_stay sub/nested.mkv "$W/w1" "scan is top-level only, no recursion"
exit 0
