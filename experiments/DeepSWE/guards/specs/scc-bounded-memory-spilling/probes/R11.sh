#!/bin/bash
# R11: under --bounded-memory the combined --format-multi stdout keeps the unbounded ordering/concatenation of
# sections (csv-stream rows where unbounded prints them, then the other stdout sections in spec order, each
# followed by a newline). Single walker/worker so the unbounded csv-stream row order is reproducible.
. "$(dirname "$0")/lib.sh"
mkfixture fx
HINT="note: with --sort, csv-stream rows must be sorted in bounded mode, and unbounded --format-multi csv-stream must sort them the same way"
ident 1 csv:stdout,json:stdout,csv-stream:stdout,json2:stdout  stdout "${ONEW[@]}" --sort lines fx
ident 2 json:stdout,csv-stream:stdout,csv:stdout               stdout "${ONEW[@]}" --sort name fx
ident 1 json:stdout,csv:@D@/c.csv,json2:stdout,csv:stdout       stdout "${ONEW[@]}" --by-file fx
ident 1 json2:stdout,json:stdout,csv-stream:stdout             stdout "${ONEW[@]}" fx
# tabular is only required to keep its totals, so check the sections around it instead of all bytes
rm -rf "$T/u" "$T/b"; mkdir -p "$T/u" "$T/b"
run_scc "$T/u/run" --format-multi json:stdout,tabular:stdout,csv:stdout fx
[ "$(rc_of "$T/u/run")" = 0 ] || { echo "cannot evaluate: unbounded run failed"; exit 2; }
bm "$SPILL" 1
run_scc "$T/b/run" "${BM[@]}" --format-multi json:stdout,tabular:stdout,csv:stdout fx
[ "$(rc_of "$T/b/run")" = 0 ] || bounded_fail "$T/b/run" "scc --bounded-memory --bounded-memory-max-in-memory-files 1 --format-multi json:stdout,tabular:stdout,csv:stdout fx"
msg=$($PY middle "$T/u/run.out" "$T/b/run.out"); rc=$?
[ $rc = 2 ] && { echo "cannot evaluate: $msg"; exit 2; }
[ $rc = 0 ] || report "scc --bounded-memory (max=1) --format-multi json:stdout,tabular:stdout,csv:stdout fx: $msg"
finish
