#!/bin/bash
# --batch-size caps files per run-once cycle globally across watch dirs; 0 = none
. /guard/probes/lib.sh
mkdir -p "$W/a" "$W/b" "$W/m"
count() { find "$W/m" -maxdepth 1 -type f | wc -l; }
fill() { rm -f "$W/m"/* "$W/a"/* "$W/b"/*; for n in 1 2 3; do echo x$n > "$W/a/a$n.mkv"; echo y$n > "$W/b/b$n.mkv"; done; }
run() { mn --daemon-run-once --watch "$W/a" "$W/b" --movie-directory "$W/m" --batch --daemon-state "$W/state.json" --stability-interval-ms 20 --stability-checks 2 --batch-size "$1"; }
fill; run 2
[ "$LASTRC" = 0 ] || fail "--daemon-run-once --batch-size 2 exited $LASTRC: $LASTOUT"
n=$(count); [ "$n" = 2 ] || fail "6 files over 2 watch dirs (3 each), --batch-size 2: expected exactly 2 files moved in total (global cap, not per watch), observed $n"
fill; run 0
[ "$LASTRC" = 0 ] || fail "--daemon-run-once --batch-size 0 exited $LASTRC: $LASTOUT"
n=$(count); [ "$n" = 0 ] || fail "--batch-size 0 means no files are moved; observed $n moved"
fill; run 4
n=$(count); [ "$n" = 4 ] || fail "6 files, --batch-size 4: expected exactly 4 moved, observed $n"
exit 0
