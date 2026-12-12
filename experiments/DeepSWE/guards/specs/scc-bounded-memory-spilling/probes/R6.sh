#!/bin/bash
# R6: json and json2 output under --bounded-memory is byte-identical to the unbounded --format-multi output
# (summary and --by-file, several sort orders, uloc/locomo, file destinations, empty input, with stats).
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
for F in json json2; do
  ident 1    $F:stdout              stdout fx
  ident 2    $F:stdout              stdout "${ONEW[@]}" --by-file fx
  ident 1    $F:stdout              stdout "${ONEW[@]}" --by-file --sort name fx
  ident 3    $F:stdout              stdout --sort lines -u fx
  ident 1    csv:stdout,$F:@D@/j.json,csv-stream:stdout  j.json "${ONEW[@]}" --by-file fx
  ident 1000 $F:stdout              stdout fx
  ident 1    $F:stdout              stdout empty
done
ident 1    json2:stdout           stdout --locomo --sort code fx
BX=(--bounded-memory-stats)
ident 1    json:stdout,json2:stdout  stdout "${ONEW[@]}" --by-file fx
finish
