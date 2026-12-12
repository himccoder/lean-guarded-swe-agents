#!/bin/bash
source /guard/probes/lib.sh
# var a, b: int64 = 1, 2 : both names get the constraint
expect_ok on 'var a, b: int64 = 1, 2; a * 10 + b' int64 12
expect_err on 'var a, b: int64 = 1, 2; a = "x"' "type error" "a" "string" "int64"
expect_err on 'var a, b: int64 = 1, 2; b = "x"' "type error" "b" "string" "int64"
expect_ok on 'var a, b: int64 = 1, 2; a = 5; b = 6; a * 10 + b' int64 56
# without initial values both are zero values of the declared type
expect_ok on 'var a, b: int64; a + b' int64 0
expect_err on 'var a, b: int64; b = "x"' "type error" "b" "string" "int64"
exit 0
