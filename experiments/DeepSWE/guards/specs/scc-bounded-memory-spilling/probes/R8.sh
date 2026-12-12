#!/bin/bash
# R8: csv-stream output (to stdout) under --bounded-memory is byte-identical to the unbounded --format-multi
# csv-stream output. Single walker/worker so the unbounded row order is reproducible.
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
HINT="note: with --sort, csv-stream rows must be emitted in sorted order (bounded mode), and bounded output must equal unbounded, so unbounded --format-multi csv-stream must sort them the same way"
ident 1    csv-stream:stdout      stdout "${ONEW[@]}" fx
ident 1    csv-stream:stdout      stdout "${ONEW[@]}" --sort lines fx
ident 3    csv-stream:stdout      stdout "${ONEW[@]}" --sort code fx
ident 2    json:@D@/j.json,csv-stream:stdout  stdout "${ONEW[@]}" --sort name fx
ident 1000 csv-stream:stdout      stdout "${ONEW[@]}" fx
ident 1    csv-stream:stdout      stdout "${ONEW[@]}" empty
BX=(--bounded-memory-stats)
ident 1    csv-stream:stdout      stdout "${ONEW[@]}" --sort lines fx
finish
