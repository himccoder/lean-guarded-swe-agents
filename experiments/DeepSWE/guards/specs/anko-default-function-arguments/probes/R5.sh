#!/bin/bash
source /guard/probes/lib.sh
run_script 'g = 100
outer = func(x) {
  inner = func(a, b = x + g) { return a + b }
  return inner
}
println(outer(5)(1))
v = "global"
func pick(v, w = v) { return w }
println(pick("param"))
func late_user(a = late_var) { return a }
late_var = 9
println(late_user())'
bail_if_syntax
expect_out '106
param
9' 'default expressions using a global and an enclosing-function parameter; a default naming an earlier parameter that shadows a global; a default using a variable assigned after the function was defined'
exit 0
