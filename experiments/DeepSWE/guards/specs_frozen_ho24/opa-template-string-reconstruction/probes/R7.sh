#!/bin/bash
source /guard/probes/lib.sh
# literal text must survive: escaped brace, newline escape, raw multi-line template
for q in 'data.q.lit = x' 'data.q.ml = x'; do
  no_leak "$q"; sem_check "$q"
done
exit 0
