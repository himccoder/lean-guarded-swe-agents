#!/bin/bash
# R5: the bound is enforced. With --bounded-memory-stats and max K < number of files (24), the stats line reports
# peak_in_memory_files <= K; with max=1 it also reports spills > 0 (the text's own example). Several format mixes.
. "$(dirname "$0")/lib.sh"
mkfixture fx
chk() {  # chk K MULTI ARGS...
  local k=$1 multi=$2; shift 2
  rm -rf "$T/b"; mkdir -p "$T/b"
  bm "$SPILL" "$k"
  local what="scc --bounded-memory --bounded-memory-max-in-memory-files $k --bounded-memory-stats $* --format-multi $multi"
  run_scc "$T/b/run" "${BM[@]}" --bounded-memory-stats "$@" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "$what"
  stats_of "$T/b/run"
  if [ "$NSTATS" != 1 ] || [ "$PEAK" = - ] || [ "$SPILLS" = - ]; then
    report "$what: cannot read the bound: need exactly one stderr line starting 'bounded-memory:' with spills=<int> and peak_in_memory_files=<int> (found $NSTATS such line(s))"
  elif [ "$PEAK" -gt "$k" ]; then
    report "$what (24 files): stats report peak_in_memory_files=$PEAK, more than the configured maximum $k"
  elif [ "$k" = 1 ] && [ "$SPILLS" = 0 ]; then
    report "$what (24 files): stats report spills=0; with max=1 and many files spilling must occur (spills>0)"
  fi
}
chk 1 json:stdout fx
chk 1 tabular:stdout,csv:@D@/c.csv --by-file fx
chk 1 csv-stream:stdout,json2:stdout --sort lines fx
chk 2 json2:stdout,csv-stream:stdout --sort lines fx
chk 3 wide:stdout,json:stdout --by-file fx
chk 1 csv-stream:@D@/s.csv,csv:stdout "${ONEW[@]}" --by-file --sort code fx
chk 5 tabular:stdout fx
finish
