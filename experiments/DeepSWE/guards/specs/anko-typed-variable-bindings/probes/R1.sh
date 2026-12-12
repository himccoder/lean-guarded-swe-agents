#!/bin/bash
source /guard/probes/lib.sh
# Mismatching assignment is rejected; message has 'type error', variable name, source type, declared type.
expect_err on 'var x: int64 = 10; x = "a"' "type error" "x" "string" "int64"
expect_err on 'var x: int64 = 10; x = 1.5' "type error" "x" "float64" "int64"
expect_err on 'var s: string = "a"; s = 1' "type error" "s" "int64" "string"
expect_err on 'var flag: bool = true; flag = 1' "type error" "flag" "int64" "bool"
# no implicit conversion: an int64 literal is not converted to float64
expect_err on 'var f: float64 = 1.5; f = 2' "type error" "f" "int64" "float64"
# reflected names: rune -> int32 (int64 literal assigned to a rune variable)
expect_err on 'var r: rune; r = 5' "type error" "r" "int64" "int32"
# composite types
expect_err on 'var xs: []int64 = []int64{1}; xs = []string{"a"}' "type error" "xs" "[]string" "[]int64"
# matching assignments are accepted and replace the value
expect_ok on 'var x: int64 = 10; x = 20; x' int64 20
expect_ok on 'var s: string = "a"; s = "b"; s' string b
expect_ok on 'var r: rune; r = i32; r' int32 7
expect_ok on 'var f: float64 = 1.5; f = 2.5; f' float64 2.5
exit 0
