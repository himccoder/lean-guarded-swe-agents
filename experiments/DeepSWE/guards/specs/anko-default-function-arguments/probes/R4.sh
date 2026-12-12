#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b = a * 2, c = b + 1) { println(a, b, c) }
f(1)
f(1, 10)
f(1, 10, 0)
func h(a = 1, b = a + 1, c = a + b) { println(a, b, c) }
h()
h(5)
h(5, 1)
trace = ""
func t(x) { trace = trace + x; return x }
func k(a = t("a"), b = t("b"), c = t("c")) { return 0 }
k()
println(trace)'
bail_if_syntax
expect_out '1 2 3
1 10 11
1 10 0
1 2 3
5 6 11
5 1 6
abc' 'defaults using earlier parameters (b = a * 2, c = b + 1), all-defaulted function called with 0/1/2 args, and evaluation order of side-effecting defaults'
exit 0
