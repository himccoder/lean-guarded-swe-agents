#!/bin/bash
source /guard/probes/lib.sh
# template string inside a function whose argument is residual
q='data.q.fr = x'
no_leak "$q"; sem_check "$q"
exit 0
