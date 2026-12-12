#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b, c = 3) { return a + b + c }
println(f(1, 2))
try { f(1); println("no error") } catch e { println("error") }
try { f(); println("no error") } catch e { println("error") }
func g(a, b = 1) { return a + b }
try { g(); println("no error") } catch e { println("error") }
try { g(1, 2, 3); println("no error") } catch e { println("error") }'
bail_if_syntax
expect_out '6
error
error
error
error' 'func f(a, b, c = 3) and g(a, b = 1): omitting a parameter that has no default, or passing more arguments than the non-variadic function has parameters, must still be an error'
exit 0
