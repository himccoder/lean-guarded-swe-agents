#!/bin/bash
# R11 (ambiguous, advisory): a package-level variable initializer that reads an embedded variable sees its content.
. /guard/probes/lib.sh; need_harness
newcase r11
w m.txt <<'X'
hello
X
w main.go <<'X'
package main

import "fmt"

//go:embed m.txt
var s string

var n = len(s)
var up = s + "!"

func main() { fmt.Printf("%d %q\n", n, up) }
X
run_prog "$C" main.go
expect_out "R11 'var n = len(s)' where s is embedded" '6 "hello\n!"'
exit 0
