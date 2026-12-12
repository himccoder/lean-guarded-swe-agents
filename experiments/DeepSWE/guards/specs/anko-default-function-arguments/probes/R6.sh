#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b) { return a - b }
println(f(5, 3))
func v(a, b...) { println(a, len(b)) }
v(1)
v(1, 2, 3)
xs = [4, 5, 6]
v(1, xs...)
w = func() { return 7 }
println(w())
try { f(1); println("no error") } catch e { println("error") }
try { f(1, 2, 3); println("no error") } catch e { println("error") }
try { v(); println("no error") } catch e { println("error") }'
expect_out '2
1 0
1 2
1 3
7
error
error
error' 'functions without defaults: fixed params, variadic params (incl. spread call), zero params, and wrong argument counts still fail'
exit 0
