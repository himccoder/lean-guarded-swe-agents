source /guard/probes/lib.sh
expect_parse_error 'println("SHOULDNOTRUN")
func f(a = 1, b) { return a }' "named func: default param followed by non-default fixed param"
expect_parse_error 'println("SHOULDNOTRUN")
f = func(a, b = 1, c) { return a }' "anonymous func: defaulted fixed param followed by plain fixed param"
expect_parse_error 'func f(a = 1, b = 2, c, d = 4) { return a }' "default, default, plain, default"
expect_parse_error 'func f(a = 1, b, c...) { return a }' "default followed by plain fixed param, then variadic"
# valid declarations must still be accepted
expect_out 'func f(a, b = 1) { return a + b }
func g(a = 1, b = 2) { return a + b }
func h(a, b) { return a + b }
println(f(1), g(), h(1, 2))' '2 3 3' "valid declarations (defaults only at the end, or none)"
exit 0
