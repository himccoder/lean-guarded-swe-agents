#!/bin/bash
source /guard/probes/lib.sh
# nested template strings
q='data.q.nest = x'
no_leak "$q"
out="$T/r3.src"; partial_src "$q" "$out"
n=$(grep -o '\$"' "$out" | wc -l)
if [ "$n" -lt 2 ]; then echo "query '$q' (nest := \$\"o={input.a} i={\$\"in={input.b} ...\"} tail\"): expected nested template strings in residual, found $n template literal(s):"; head -c 400 "$out"; exit 1; fi
sem_check "$q"
exit 0
