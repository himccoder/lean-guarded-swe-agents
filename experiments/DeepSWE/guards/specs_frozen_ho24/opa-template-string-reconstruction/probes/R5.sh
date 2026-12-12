#!/bin/bash
source /guard/probes/lib.sh
# generated support modules: template in a negated rule becomes a support module
q='not data.q.neg'
out="$T/r5.src"; partial_src "$q" "$out"
if ! grep -q '^# Module' "$out"; then echo "probe note: no support module generated for '$q'"; exit 2; fi
no_leak "$q"
if ! grep -q '\$"' "$out"; then echo "query '$q': support module has no template-string syntax; output: $(head -c 300 "$out")"; exit 1; fi
sem_check "$q"
exit 0
