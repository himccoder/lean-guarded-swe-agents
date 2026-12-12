#!/bin/bash
source /guard/probes/lib.sh
run_script 'n = 1
func f(a, b = n) { return b }
println(f(0))
n = 2
println(f(0))
c = 0
func next() { c++; return c }
func g(a = next()) { return a }
println("defined", c)
println(g())
println(g())
func h(a, b = undefined_var_xyz) { return a }
println("h defined")
try { h(1); println("no error") } catch e { println("error") }'
bail_if_syntax
expect_out '1
2
defined 0
1
2
h defined
error' 'defaults referencing a global changed between calls, a side-effecting default call (counter), and a default referencing an undefined variable (defining must succeed, calling without that argument must fail)'
exit 0
