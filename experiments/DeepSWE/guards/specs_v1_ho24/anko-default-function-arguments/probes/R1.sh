source /guard/probes/lib.sh
expect_out 'func f(a, b = 10) { return a + b }
println(f(1))
println(f(1, 2))' $'11\n3' "named function, one default, omitted/supplied"
expect_out 'f = func(a = 1, b = 2, c = 3) { return [a, b, c] }
println(f())
println(f(9))
println(f(9, 8))
println(f(9, 8, 7))' $'[1 2 3]\n[9 2 3]\n[9 8 3]\n[9 8 7]' "anonymous function, all-default params, omitting trailing args"
expect_out 'func g(a, b="x", c=1+2*3, d=[1,2], e={"k": 4}) { return [a, b, c, d, e] }
println(g(0))' $'[0 x 7 [1 2] map[k:4]]' "defaults written without spaces / arbitrary expressions"
expect_out 'println(func(a, b = 5) { return a * b }(3))' '15' "immediately-invoked anonymous function"
exit 0
