#!/bin/bash
source /guard/probes/lib.sh
fail=0
check_invalid() {
  run_script "println(\"ran\")
$1"
  if echo "$OUT" | grep -q "^ran$" || ! echo "$OUT" | grep -q "invalid default argument declaration"; then
    echo "ran: $1  (declaration only, never called)"
    echo "expected: parse error 'invalid default argument declaration' and nothing executed"
    echo "observed (exit $RC): $(echo "$OUT" | head -3)"
    fail=1
  fi
}
# make sure the feature parses at all, otherwise we cannot tell
run_script 'func ok(a = 1) { return a }
println(ok())'
bail_if_syntax
check_invalid 'func(a = 1, b) { return a }'
check_invalid 'func f(a, b = 1, c) { return a }'
check_invalid 'func f(a = 1, b, c...) { return a }'
[ $fail -eq 0 ] && exit 0
exit 1
