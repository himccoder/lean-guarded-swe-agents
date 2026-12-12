source /guard/probes/lib.sh
expect_error 'func f(a, b = 1) { return a }
f(1, 2, 3)' "too many arguments for function with a default"
expect_error 'func f(a, b = 1) { return a }
f()' "omitting a required (non-default) parameter"
expect_error 'func f(a, b, c = 1) { return a }
f(1)' "omitting a required parameter before a defaulted one"
expect_error 'func f(a = 1) { return a }
f(1, 2)' "too many arguments for all-default function"
exit 0
