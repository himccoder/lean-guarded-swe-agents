#!/bin/bash
# R14: when bounded mode has to spill (max=1 with 24 files, the text's example), at least one non-empty regular
# file is left directly in the configured spill directory after the process has exited (fresh, pre-existing,
# relative spill dirs; several format mixes).
. "$(dirname "$0")/lib.sh"
mkfixture fx
chk() {  # chk DIR K MULTI ARGS...
  local d=$1 k=$2 multi=$3; shift 3
  rm -rf "$T/b"; mkdir -p "$T/b"
  bm "$d" "$k"
  local what="scc --bounded-memory --bounded-memory-dir $d --bounded-memory-max-in-memory-files $k $* --format-multi $multi"
  run_scc "$T/b/run" "${BM[@]}" "$@" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "$what"
  local n; n=$(cd "$T" && find "$d" -mindepth 1 -maxdepth 1 -type f -size +0c 2>/dev/null | wc -l)
  if [ "$n" -lt 1 ]; then
    local deep; deep=$(cd "$T" && find "$d" -mindepth 2 -type f -size +0c 2>/dev/null | wc -l)
    local extra=""; [ "$deep" -gt 0 ] && extra=" ($deep non-empty file(s) only in subdirectories; they must be directly in the spill dir)"
    report "after '$what' (24 files) exited, the spill dir $d contains no non-empty regular file directly inside it$extra; spill files must stay until process exit"
  fi
}
chk "$T/s1"        1 json:stdout fx
mkdir -p "$T/s2"
chk "$T/s2"        1 tabular:stdout,csv-stream:@D@/s.csv --sort lines fx
chk rel/s3         1 csv:stdout,json2:stdout --by-file --bounded-memory-stats fx
chk "$T/s4"        1 csv-stream:stdout "${ONEW[@]}" --sort code fx
finish
