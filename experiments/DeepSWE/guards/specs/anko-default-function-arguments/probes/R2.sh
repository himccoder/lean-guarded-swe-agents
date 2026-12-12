#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b = 5) { println(a, b) }
f(1, 0)
f(1, false)
func g(a, b = 5) { println(a, b == nil) }
g(1, nil)'
bail_if_syntax
expect_out '1 0
1 false
1 true' 'f(a, b = 5) called with explicit b = 0, false and nil (explicit arguments must not be replaced by the default)'
exit 0
