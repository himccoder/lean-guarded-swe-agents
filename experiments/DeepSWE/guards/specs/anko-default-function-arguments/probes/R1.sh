#!/bin/bash
source /guard/probes/lib.sh
run_script 'func f(a, b = 10, c = 20) { println("f", a, b, c) }
f(1)
f(1, 2)
f(1, 2, 3)
g = func(a = 1, b = 2) { println("g", a, b) }
g()
g(5)
g(5, 6)
func(x, y = 7) { println("h", x, y) }(1)'
bail_if_syntax
expect_out 'f 1 10 20
f 1 2 20
f 1 2 3
g 1 2
g 5 2
g 5 6
h 1 7' 'named, anonymous and immediately-invoked functions with defaults, called omitting trailing arguments'
exit 0
