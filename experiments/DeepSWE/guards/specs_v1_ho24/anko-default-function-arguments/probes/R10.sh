source /guard/probes/lib.sh
expect_out 'func f(a, b) { return a - b }
println(f(5, 3))
g = func(x) { return x * 2 }
println(g(4))
func v(a, rest...) { return [a, len(rest)] }
println(v(1))
println(v(1, 2, 3))
func z() { return "z" }
println(z())' $'2\n8\n[1 0]\n[1 2]\nz' "functions without defaults behave as before"
run_anko 'func f(a, b) { return a }
f(1)'
if [ "$RC" -eq 0 ] || ! printf '%s' "$OUT" | grep -q 'function wants 2 arguments but received 1'; then
  echo "func f(a, b) called as f(1): expected error containing 'function wants 2 arguments but received 1'"
  echo "observed (exit $RC): $(printf '%s' "$OUT" | head -3 | tr '\n' '|')"; exit 1
fi
expect_out 'a = 1
b = 1
println(a == b, a != b)
x = func(p, q) { return p == q }
println(x(1, 1), x(1, 2))
y = [1, 2, 3]
println(y[1], len(y))' $'true false\ntrue false\n2 3' "other syntax involving = and == unaffected"
exit 0
