source /guard/probes/lib.sh
expect_out 'base = 100
func f(a, b = base + a) { return b }
println(f(1))' '101' "default sees an outer-scope variable"
expect_out 'func mk(k) {
  return func(x, y = k * 2) { return x + y }
}
h = mk(5)
println(h(1))
println(h(1, 1))' $'11\n2' "default in a closure sees variable of the enclosing function"
expect_out 'func outer() {
  local = 7
  func inner(a = local) { return a }
  return inner()
}
println(outer())' '7' "default sees a local variable visible at the definition"
exit 0
