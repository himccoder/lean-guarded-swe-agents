source /guard/probes/lib.sh
expect_out 'func f(a, b = a + 1, c = a + b) { return [a, b, c] }
println(f(1))
println(f(1, 10))
println(f(1, 10, 100))' $'[1 2 3]\n[1 10 11]\n[1 10 100]' "later defaults must see earlier bound parameters (including supplied ones)"
expect_out 'log = []
func t(x) { log += x; return x }
func f(a = t("a"), b = t("b"), c = t("c")) { return 0 }
f()
println(log)
log = []
f("given")
println(log)' $'[a b c]\n[b c]' "defaults must be evaluated left to right"
expect_out 'func f(a = 1, b = a * 2, c = b * 2, d = c * 2) { return d }
println(f())
println(f(5))
println(f(5, 1))' $'8\n40\n8' "chained defaults"
exit 0
