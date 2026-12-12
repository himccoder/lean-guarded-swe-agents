#!/bin/bash
# R23: opt-in: without --bounded-memory, existing outputs are unchanged.  Six unbounded runs (format-multi with
# tabular/wide/json/json2/csv to stdout, csv --by-file, single-format csv-stream, format-multi with csv-stream in
# the middle, default tabular, json2 --sort lines) must reproduce the bytes recorded on the unmodified repository.
. /guard/probes/lib.sh; need_scc
G=/guard/probes/golden
[ -f "$G/g1.out" ] || { echo "could not evaluate: golden outputs missing in $G"; exit 2; }
golden_runs
desc=([1]='--format-multi tabular:stdout,wide:stdout,json:stdout,json2:stdout,csv:stdout <tree>' [2]='--by-file --format-multi csv:stdout <tree>' [3]='--format csv-stream --file-process-job-workers 1 <20 files>' [4]='--format-multi json:stdout,csv-stream:stdout,csv:stdout --file-process-job-workers 1 <20 files>' [5]='<tree> (default tabular)' [6]='--format json2 --sort lines <tree>')
for i in 1 2 3 4 5 6; do
  rc=$(cat "$T/g$i.rc")
  if [ "$rc" -ne 0 ]; then echo "unbounded run 'scc ${desc[$i]}' exited $rc (exited 0 before the change)"; exit 1; fi
  if ! cmp -s "$G/g$i.out" "$T/g$i.out"; then
    echo "unbounded run 'scc ${desc[$i]}' output changed versus the original code ($(cmp "$G/g$i.out" "$T/g$i.out" 2>&1 | head -1 | sed 's|/guard/probes/golden/||; s|'"$T"'/||'))"
    echo "  original starts: $(head -c 120 "$G/g$i.out" | tr '\n' '|')"
    echo "  now starts:      $(head -c 120 "$T/g$i.out" | tr '\n' '|')"
    exit 1
  fi
done
exit 0
