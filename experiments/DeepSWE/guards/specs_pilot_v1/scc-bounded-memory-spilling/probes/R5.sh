#!/bin/bash
# R5: never more than MAX file records in memory: the stats field peak_in_memory_files=<M> satisfies M <= MAX.
. /guard/probes/lib.sh; need_scc
mktree tr
for m in 1 3; do
  bounded b$m "$T/spill$m" $m --bounded-memory-stats --format-multi "json:stdout,csv:stdout" tr
  expect_ok b$m "bounded run with max=$m, --bounded-memory-stats, --format-multi json:stdout,csv:stdout on 30 files"
  line=$(stats_lines b$m | head -1)
  peak=$(stats_field "$line" peak_in_memory_files)
  if [ -z "$peak" ]; then
    echo "max=$m on 30 files with --bounded-memory-stats: no stderr line 'bounded-memory: ... peak_in_memory_files=<M>' found, so the in-memory bound cannot be verified; stderr: $(head -c 200 "$T/b$m.err" | tr '\n' '|')"
    exit 1
  fi
  if [ "$peak" -gt "$m" ]; then
    echo "--bounded-memory-max-in-memory-files $m on 30 files: stats report peak_in_memory_files=$peak > $m (must never retain more than the max); line: $line"
    exit 1
  fi
done
exit 0
