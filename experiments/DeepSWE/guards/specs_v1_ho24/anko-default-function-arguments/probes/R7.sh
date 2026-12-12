source /guard/probes/lib.sh
expect_out 'func f(a, b = 2, rest...) { return [a, b, rest] }
println(f(1))
println(f(1, 5))
println(f(1, 5, 6, 7))' $'[1 2 []]\n[1 5 []]\n[1 5 [6 7]]' "variadic after defaulted fixed params (named function)"
expect_out 'f = func(a = 1, b = a + 1, rest...) { return [a, b, len(rest)] }
println(f())
println(f(4))
println(f(4, 4, 4, 4))' $'[1 2 0]\n[4 5 0]\n[4 4 2]' "variadic after defaulted fixed params (anonymous, chained default)"
exit 0
