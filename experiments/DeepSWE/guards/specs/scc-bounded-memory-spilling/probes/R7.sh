#!/bin/bash
# R7: csv output under --bounded-memory is byte-identical to the unbounded --format-multi csv output
# (language summary, and per-file rows with --by-file, under several sort orders, file destination, empty input).
. "$(dirname "$0")/lib.sh"
mkfixture fx; mkdir -p empty
ident 1    csv:stdout             stdout fx
ident 1    csv:stdout             stdout --by-file fx
ident 2    csv:stdout             stdout --by-file --sort lines fx
ident 3    csv:stdout             stdout --by-file --sort code fx
ident 1    csv:stdout             stdout -u --sort name fx
ident 1    json:stdout,csv:@D@/c.csv  c.csv --by-file fx
ident 1000 csv:stdout             stdout --by-file fx
ident 1    csv:stdout             stdout empty
BX=(--bounded-memory-stats)
ident 1    csv:stdout             stdout --by-file --sort name fx
finish
