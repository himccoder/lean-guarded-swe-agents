#!/bin/bash
source /guard/probes/lib.sh
# nil assignment to primitive types is an error; source type is <nil>; names are reflected Go type names
expect_err on 'var n: int; n = nil' "type error" "n" "<nil>" "int"
expect_err on 'var n: int64 = 1; n = nil' "type error" "n" "<nil>" "int64"
expect_err on 'var s: string = "a"; s = nil' "type error" "s" "<nil>" "string"
expect_err on 'var b: bool = true; b = nil' "type error" "b" "<nil>" "bool"
expect_err on 'var f: float64 = 1.5; f = nil' "type error" "f" "<nil>" "float64"
expect_err on 'var r: rune; r = nil' "type error" "r" "<nil>" "int32"
expect_err on 'var c: byte; c = nil' "type error" "c" "<nil>" "uint8"
# inside another scope
expect_err on 'var n: int64 = 1
func() { n = nil }()' "type error" "n" "<nil>" "int64"
exit 0
