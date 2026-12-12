source /guard/probes/lib.sh
expect_out 'func f(a, b = 2, c = a + b) { return [a, b, c] }
xs = [1]
println(f(xs...))
ys = [1, 5]
println(f(ys...))' $'[1 2 3]\n[1 5 6]' "calling with spread argument (xs...) that omits trailing args"
expect_out 'func f(a, b = 3) { return a * b }
g = f
println(g(2))
println(g(2, 4))
m = {"fn": f}
println(m["fn"](5))' $'6\n8\n15' "function with defaults called through variable / map value"
expect_out 'func fact(n, acc = 1) {
  if n <= 1 { return acc }
  return fact(n - 1, acc * n)
}
println(fact(5))' '120' "recursion using a default accumulator"
expect_out 'func f(a, b = 2) { return a + b }
func g(x = f(1), y = f(x, x)) { return [x, y] }
println(g())' '[3 6]' "defaults that call other functions with defaults"
expect_out 'func f(a = 1) { return a }
r = []
for i = 0; i < 3; i++ { r += f() + i }
println(r)' '[1 2 3]' "defaults inside a loop, repeated calls"
exit 0
