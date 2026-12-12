#!/bin/bash
source /guard/probes/lib.sh
run_script 'func ok(a = 1) { return a }
println(ok())'
bail_if_syntax
msg=0
for decl in 'func f(a, b... = 1) { return a }' 'func f(a, b = 1...) { return a }'; do
  run_script "println(\"ran\")
$decl"
  if echo "$OUT" | grep -q "^ran$" || [ "$RC" -eq 0 ]; then
    echo "ran: $decl  (declaration only, never called)"
    echo "expected: parse error 'invalid default argument declaration' (a variadic parameter cannot declare a default value)"
    echo "observed (exit $RC): $(echo "$OUT" | head -3)"
    exit 1
  fi
  echo "$OUT" | grep -q "invalid default argument declaration" && msg=1
done
if [ $msg -eq 0 ]; then
  echo "ran: variadic parameter with a default value, e.g. func f(a, b... = 1) { return a }"
  echo "expected: parse error 'invalid default argument declaration'"
  echo "observed: rejected, but with a different message: $(echo "$OUT" | head -2)"
  exit 1
fi
exit 0
