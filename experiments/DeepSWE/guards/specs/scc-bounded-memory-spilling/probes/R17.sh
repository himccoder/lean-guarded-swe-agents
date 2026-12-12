#!/bin/bash
# R17: with --bounded-memory-stats, stderr has exactly one line beginning "bounded-memory:" and it contains the
# integer fields spills=<N> and peak_in_memory_files=<M>; the line is not printed to stdout. Checked with one and
# with many --format-multi outputs, stdout and file destinations, spilling and non-spilling runs, empty input.
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
chk() {  # chk K MULTI ARGS...
  local k=$1 multi=$2; shift 2
  rm -rf "$T/b"; mkdir -p "$T/b"
  bm "$SPILL" "$k"
  local what="scc --bounded-memory --bounded-memory-max-in-memory-files $k --bounded-memory-stats $* --format-multi $multi"
  run_scc "$T/b/run" "${BM[@]}" --bounded-memory-stats "$@" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "$what"
  stats_of "$T/b/run"
  local first; first=$(grep -m1 '^bounded-memory:' "$T/b/run.err" | cut -c1-150)
  if [ "$NSTATS" != 1 ]; then
    report "$what: expected exactly one stderr line beginning 'bounded-memory:', found $NSTATS${first:+ (first: '$first')}"
  elif [ "$SPILLS" = - ] || [ "$PEAK" = - ]; then
    report "$what: the stderr line '$first' must include integer fields spills=<N> and peak_in_memory_files=<M>"
  elif grep -q '^bounded-memory:' "$T/b/run.out"; then
    report "$what: a 'bounded-memory:' stats line was printed to stdout; it belongs on stderr only"
  fi
}
chk 1    json:stdout fx
chk 1000 json:stdout fx
chk 1    tabular:stdout,wide:stdout,json:@D@/j.json,csv:@D@/c.csv,csv-stream:@D@/s.csv,json2:stdout --sort lines --by-file fx
chk 2    csv-stream:stdout,csv:stdout "${ONEW[@]}" fx
chk 3    csv-stream:@D@/s.csv fx
chk 1    json:stdout empty
finish
