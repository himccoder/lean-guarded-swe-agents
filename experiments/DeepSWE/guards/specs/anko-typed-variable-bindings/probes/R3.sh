#!/bin/bash
source /guard/probes/lib.sh
# constraints hold in any scope: assignment from nested function, closure, if, for bodies
expect_err on 'var x: int64 = 1
func() { x = "a" }()' "type error" "x" "string" "int64"
expect_err on 'var x: int64 = 1
func() { func() { x = "a" }() }()' "type error" "x" "string" "int64"
expect_err on 'var x: int64 = 1
if true { x = "a" }' "type error" "x" "string" "int64"
expect_err on 'var x: int64 = 1
for i in [1, 2] { x = "a" }' "type error" "x" "string" "int64"
expect_err on 'var x: int64 = 1
f = func() { x = 2.5 }
f()' "type error" "x" "float64" "int64"
# a typed declaration inside a function constrains assignments inside that function
expect_err on 'f = func() { var y: string = "a"
y = 1 }
f()' "type error" "y" "int64" "string"
# conforming assignments from inner scopes update the outer variable
expect_ok on 'var x: int64 = 1
func() { x = 2 }()
if true { x = x + 1 }
for i in [1, 2] { x = x + 10 }
x' int64 23
exit 0
