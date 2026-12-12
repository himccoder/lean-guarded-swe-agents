#!/bin/bash
source /guard/probes/lib.sh
# simple residual template strings (rule output, expression, known+unknown interpolations)
for q in 'data.q.a = x' 'data.q.calc = x' 'data.q.mix = x'; do
  no_leak "$q"
  out="$T/r1.src"; partial_src "$q" "$out"
  if ! grep -q '\$"' "$out" && ! grep -q '\$`' "$out"; then
    echo "query '$q': residual contains no template-string syntax (\$\"...{...}\"); output was: $(head -c 300 "$out")"; exit 1
  fi
  sem_check "$q"
done
exit 0
