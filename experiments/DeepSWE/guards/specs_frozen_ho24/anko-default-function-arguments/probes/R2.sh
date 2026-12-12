source /guard/probes/lib.sh
expect_out 'n = 0
func f(a = n) { return a }
println(f())
n = 1
println(f())
n = 2
println(f())
println(f(7))' $'0\n1\n2\n7' "default must be evaluated at each call (not at definition time)"
expect_out 'c = 0
func next() { c++; return c }
func f(a = next()) { return a }
println(f())
println(f())
println(f(100))
println(f())
println(c)' $'1\n2\n100\n3\n3' "default expression must run only on calls that omit the argument, once per omitted parameter"
expect_out 'func f(a = missing_var_xyz) { return 1 }
println(f(5))' '1' "default must not be evaluated when the argument is supplied"
exit 0
