#!/bin/bash
# R12: under --bounded-memory with --sort <key>, csv-stream emits all rows in that sorted order
# (numeric keys descending as scc sorts them elsewhere, name ascending by file name or location; ties in any order).
. "$(dirname "$0")/lib.sh"
mkfixture fx
chk() {  # chk K KEY MULTI SRC ARGS...  (SRC = stdout or a file name under $T/b)
  local k=$1 key=$2 multi=$3 src=$4; shift 4
  rm -rf "$T/b"; mkdir -p "$T/b"
  bm "$SPILL" "$k"
  run_scc "$T/b/run" "${BM[@]}" "$@" --sort "$key" --format-multi "${multi//@D@/$T/b}"
  [ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "scc --bounded-memory --bounded-memory-max-in-memory-files $k --sort $key $* --format-multi $multi"
  local f=$T/b/run.out; [ "$src" = stdout ] || f=$T/b/$src
  [ -f "$f" ] || { report "scc --bounded-memory (max=$k) --sort $key --format-multi '$multi': $src was not written"; return; }
  local msg; msg=$($PY sorted "$f" "$key" "$NFILES") || report "scc --bounded-memory (max=$k) --sort $key $* --format-multi '$multi': $msg"
}
for key in lines code complexity comments name; do
  chk 1 "$key" csv-stream:stdout stdout fx
done
chk 3    lines  csv-stream:stdout stdout "${ONEW[@]}" fx
chk 2    code   json:@D@/j.json,csv-stream:@D@/s.csv s.csv fx
chk 1000 blanks csv-stream:stdout stdout fx
chk 1    name   tabular:@D@/t.txt,csv-stream:stdout stdout --bounded-memory-stats --by-file fx
finish
