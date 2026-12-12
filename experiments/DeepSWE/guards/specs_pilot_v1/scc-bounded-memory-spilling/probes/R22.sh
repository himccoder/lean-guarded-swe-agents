#!/bin/bash
# R22: without --bounded-memory-stats a bounded run prints no "bounded-memory:" stats line (stats are opt-in).
. /guard/probes/lib.sh; need_scc
mktree tr
bounded b "$T/spill" 1 --format-multi "json:stdout,csv:stdout" tr
expect_ok b "bounded max=1 without --bounded-memory-stats"
if grep -q '^bounded-memory:' "$T/b.err" "$T/b.out"; then
  echo "bounded run WITHOUT --bounded-memory-stats printed a stats line: $(grep -h '^bounded-memory:' "$T/b.err" "$T/b.out" | head -1)"; exit 1
fi
exit 0
