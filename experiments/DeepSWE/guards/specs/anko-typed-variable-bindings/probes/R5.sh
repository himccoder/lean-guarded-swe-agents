#!/bin/bash
source /guard/probes/lib.sh
# each var declaration creates a new binding, not inheriting any constraint
expect_ok on 'var x: int64 = 1; var x = "a"; x = "b"; x' string b
expect_ok on 'var x: int64 = 1; var x: string = "a"; x = "b"; x' string b
expect_err on 'var x: string = "a"; var x: int64 = 1; x = "b"' "type error" "x" "string" "int64"
expect_ok on 'var x: int64 = 1
func() { var x = "a"; x = "b" }()
x' int64 1
expect_ok on 'var x: int64 = 1
func() { var x: string = "a"; x = "b" }()
x = 2
x' int64 2
# the outer constraint still applies after the inner redeclaration
expect_err on 'var x: int64 = 1
func() { var x = "a"; x = "b" }()
x = "c"' "type error" "x" "string" "int64"
exit 0
