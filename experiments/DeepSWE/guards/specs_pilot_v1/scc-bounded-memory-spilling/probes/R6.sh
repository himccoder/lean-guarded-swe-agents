#!/bin/bash
# R6: max=1 with many files (and two formats that both need every record) => stats report spills > 0.
. /guard/probes/lib.sh; need_scc
mktree tr
bounded b "$T/spill" 1 --bounded-memory-stats --format-multi "json:stdout,csv:stdout" tr
expect_ok b "bounded run with max=1, --bounded-memory-stats, --format-multi json:stdout,csv:stdout on 30 files"
line=$(stats_lines b | head -1)
sp=$(stats_field "$line" spills)
if [ -z "$sp" ]; then
  echo "max=1 on 30 files with --bounded-memory-stats: no stderr line 'bounded-memory: ... spills=<N>' found; stderr: $(head -c 200 "$T/b.err" | tr '\n' '|')"
  exit 1
fi
if [ "$sp" -lt 1 ]; then
  echo "--bounded-memory-max-in-memory-files 1 with 30 files: expected spills>0, stats line reports spills=$sp ($line)"
  exit 1
fi
exit 0
