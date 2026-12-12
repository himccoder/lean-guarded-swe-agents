#!/bin/bash
source /guard/probes/lib.sh
# original components preserved: literal text + residual interpolations kept, generated bindings folded away
out="$T/r2.src"; partial_src 'data.q.a = x' "$out"
if ! grep -Eq '\$"x=\{ *input\.x *\} y=\{ *input\.y *\}"' "$out"; then
  echo "query 'data.q.a = x' (rule a := \$\"x={input.x} y={input.y}\"): expected residual to contain \$\"x={input.x} y={input.y}\"; observed:"
  head -c 400 "$out"; exit 1
fi
if grep -q '__local' "$out"; then
  echo "query 'data.q.a = x': residual still contains generated __local variables instead of the original template string:"
  head -c 400 "$out"; exit 1
fi
exit 0
