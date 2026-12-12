#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b = 2, c...) { println(a, b, len(c)) }
f(1)
f(1, 3)
f(1, 3, 4, 5)
func g(a = 1, b = 2, rest...) { println(a, b, len(rest)) }
g()
g(9, 8, 7)
func h(a, b = 2, c...) { println(c[0], c[1]) }
h(1, 3, 4, 5)'
if echo "$OUT" | grep -q "invalid default argument declaration"; then
  echo "ran: func f(a, b = 2, c...) { ... }  (variadic parameter following a defaulted fixed parameter)"
  echo "expected: accepted; observed parse error: $(echo "$OUT" | head -2)"
  exit 1
fi
bail_if_syntax
expect_out '1 2 0
1 3 0
1 3 2
1 2 0
9 8 1
4 5' 'variadic parameter after defaulted fixed parameters: f(1), f(1,3), f(1,3,4,5), and an all-defaulted function with a variadic tail'
exit 0
