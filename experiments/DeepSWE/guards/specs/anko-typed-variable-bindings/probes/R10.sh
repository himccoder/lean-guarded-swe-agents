#!/bin/bash
source /guard/probes/lib.sh
# TypedBindings disabled: syntax parses and executes, assignments behave dynamically
expect_ok off 'var x: int64 = 10; x' int64 10
expect_ok off 'var x: int64; x' int64 0
expect_ok off 'var a, b: int64 = 1, 2; a + b' int64 3
expect_ok off 'var x: int64 = 10; x = "a"; x' string a
expect_ok off 'var x: int64 = 10; x = 1.5; x' float64 1.5
expect_ok off 'var n: int64 = 1; n = nil; n' '<nil>' '<nil>'
expect_ok off 'var a, b: int64 = 1, 2; b = "s"; b' string s
expect_ok off 'var x: int64 = 1
func() { x = "a" }()
x' string a
expect_ok off 'var r: rune; r = 5; r' int64 5
exit 0
