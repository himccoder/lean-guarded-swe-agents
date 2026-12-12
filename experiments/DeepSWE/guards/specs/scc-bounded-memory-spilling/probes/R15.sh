#!/bin/bash
# R15: a spill directory that does not exist (nested absolute or relative path) is created; the run succeeds and the
# directory exists afterwards (also when max is large enough that nothing has to be spilled).
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
chk() {  # chk DIR K MULTI ARGS...
  local d=$1 k=$2 multi=$3; shift 3
  rm -rf "$T/b"; mkdir -p "$T/b"
  bm "$d" "$k"
  local what="scc --bounded-memory --bounded-memory-dir $d --bounded-memory-max-in-memory-files $k $* --format-multi $multi"
  run_scc "$T/b/run" "${BM[@]}" "$@" --format-multi "$multi"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "$what (spill dir did not exist before)"
  (cd "$T" && [ -d "$d" ]) || report "'$what': the spill dir $d did not exist before the run and still does not exist after it (it must be created)"
}
chk "$T/new1/a/b/spill" 1    json:stdout fx
chk rel2/x/spill        2    tabular:stdout,csv:stdout --by-file fx
chk "$T/new3/spill"     1    csv-stream:stdout --bounded-memory-stats --sort lines fx
chk "$T/new4/spill"     1000 json:stdout fx
chk "$T/new5/spill"     1    json:stdout empty
finish
