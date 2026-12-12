source /guard/probes/lib.sh
expect_parse_error 'println("SHOULDNOTRUN")
func f(a, b... = 1) { return a }' "variadic parameter with a default (named function)"
expect_parse_error 'f = func(a = 1, b... = 2) { return a }' "variadic parameter with a default (anonymous function, after defaulted fixed param)"
expect_parse_error 'func f(args... = []) { return 1 }' "sole variadic parameter with a default"
exit 0
