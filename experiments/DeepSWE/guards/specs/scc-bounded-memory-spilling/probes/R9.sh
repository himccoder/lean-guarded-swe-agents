#!/bin/bash
# R9: under --bounded-memory, csv-stream:<file> writes into <file> exactly the bytes that the unbounded
# csv-stream:stdout output prints (same flags). Single walker/worker so the reference order is reproducible.
# (What bounded mode prints on stdout for a csv-stream file destination is not checked.)
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
case_() {  # case_ K MULTI(@F@ = destination) DEST ARGS...
  local k=$1 multi=$2 dest=$3; shift 3
  rm -rf "$T/u" "$T/b"; mkdir -p "$T/u" "$T/b"
  run_scc "$T/u/run" "$@" --format-multi csv-stream:stdout
  [ "$(rc_of "$T/u/run")" = 0 ] || { echo "cannot evaluate: unbounded csv-stream:stdout run failed"; exit 2; }
  rm -f "$dest"
  bm "$SPILL" "$k"
  local m=${multi//@F@/$dest}
  run_scc "$T/b/run" "${BM[@]}" "${BX[@]}" "$@" --format-multi "$m"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "scc --bounded-memory --bounded-memory-max-in-memory-files $k $* --format-multi $m"
  if [ ! -f "$dest" ]; then
    report "scc --bounded-memory (max=$k ${BX[*]}) $* --format-multi '$m': file $dest was not created (bounded mode must honor the csv-stream file destination)"
  elif ! cmp -s "$T/u/run.out" "$dest"; then
    report "scc --bounded-memory (max=$k ${BX[*]}) $* --format-multi '$m': $dest differs from the bytes unbounded 'csv-stream:stdout' prints: $(first_diff "$T/u/run.out" "$dest")"
  fi
}
case_ 1    csv-stream:@F@             "$T/out1.csv" "${ONEW[@]}" fx
case_ 1    csv-stream:@F@             "$T/out2.csv" "${ONEW[@]}" --sort lines fx
case_ 3    json:stdout,csv-stream:@F@ "$T/out3.csv" "${ONEW[@]}" --sort name fx
case_ 1000 csv-stream:@F@             rel4.csv      "${ONEW[@]}" fx
case_ 1    csv-stream:@F@             "$T/out5.csv" "${ONEW[@]}" empty
BX=(--bounded-memory-stats)
case_ 1    csv-stream:@F@,csv:stdout  "$T/out6.csv" "${ONEW[@]}" --by-file --sort code fx
finish
