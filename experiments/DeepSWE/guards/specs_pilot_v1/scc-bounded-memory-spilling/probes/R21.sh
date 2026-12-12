#!/bin/bash
# R21: with --bounded-memory-stats, stderr has exactly one line starting with "bounded-memory:", and it contains
# integer fields spills=<N> and peak_in_memory_files=<M>; stdout carries no such line.
. /guard/probes/lib.sh; need_scc
mktree tr
for m in 2 1000; do
  bounded b$m "$T/spill$m" $m --bounded-memory-stats --format-multi "json:stdout,csv:stdout" tr
  expect_ok b$m "bounded max=$m --bounded-memory-stats"
  n=$(stats_lines b$m | wc -l)
  if [ "$n" -ne 1 ]; then
    echo "max=$m with --bounded-memory-stats: expected exactly 1 stderr line starting with 'bounded-memory:', found $n; stderr: $(head -c 250 "$T/b$m.err" | tr '\n' '|')"
    exit 1
  fi
  line=$(stats_lines b$m)
  for f in spills peak_in_memory_files; do
    if [ -z "$(stats_field "$line" $f)" ]; then
      echo "max=$m: stats line lacks an integer field '$f=<int>': $line"; exit 1
    fi
  done
  if grep -q '^bounded-memory:' "$T/b$m.out"; then
    echo "max=$m: the 'bounded-memory:' stats line also appears on stdout (it must go to stderr and stdout must stay the format output)"; exit 1
  fi
done
exit 0
