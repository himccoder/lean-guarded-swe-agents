#!/bin/bash
# R10: tabular and wide output under --bounded-memory have the same aggregate totals (the "Total" row numbers)
# as the unbounded --format-multi output.
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
tot() {  # tot K MULTI WHICH ARGS...
  local k=$1 multi=$2 which=$3; shift 3
  rm -rf "$T/u" "$T/b"; mkdir -p "$T/u" "$T/b"
  run_scc "$T/u/run" "$@" --format-multi "${multi//@D@/$T/u}"
  [ "$(rc_of "$T/u/run")" = 0 ] || { echo "cannot evaluate: unbounded run failed"; exit 2; }
  bm "$SPILL" "$k"
  run_scc "$T/b/run" "${BM[@]}" "${BX[@]}" "$@" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "scc --bounded-memory --bounded-memory-max-in-memory-files $k $* --format-multi $multi"
  local fu=$T/u/run.out fb=$T/b/run.out
  [ "$which" = stdout ] || { fu=$T/u/$which; fb=$T/b/$which; }
  [ -f "$fb" ] || { report "scc --bounded-memory (max=$k) $* --format-multi '$multi': $which was not written"; return; }
  local msg rc; msg=$($PY totals "$fu" "$fb"); rc=$?
  [ $rc = 2 ] && { echo "cannot evaluate: $msg"; exit 2; }
  [ $rc = 0 ] || report "scc --bounded-memory (max=$k ${BX[*]}) $* --format-multi '$multi' ($which): $msg"
}
for F in tabular wide; do
  tot 1    $F:stdout                    stdout fx
  tot 2    $F:stdout                    stdout --by-file fx
  tot 1    json:stdout,$F:@D@/t.txt     t.txt fx
  tot 3    $F:stdout,csv-stream:stdout  stdout --sort lines --by-file fx
  tot 1    $F:stdout                    stdout empty
done
tot 2    tabular:stdout,wide:stdout   stdout -u fx
BX=(--bounded-memory-stats)
tot 1    tabular:stdout               stdout --by-file fx
tot 1    wide:stdout                  stdout fx
finish
