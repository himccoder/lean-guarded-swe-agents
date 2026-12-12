#!/bin/bash
source /guard/probes/lib.sh
# several residual queries (multiple rule bodies), alone and combined with negation/support modules
for q in 'data.q.multi[x]' 'not data.q.neg; data.q.multi[x]'; do
  no_leak "$q"; sem_check "$q"
done
exit 0
