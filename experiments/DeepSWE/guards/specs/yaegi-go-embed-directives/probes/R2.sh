#!/bin/bash
# R2: content is present by the time the first interpreted statement runs and is not overwritten by
# the interpreter's standard variable initialization.
. /guard/probes/lib.sh; need_harness
newcase r2
w msg.txt <<'X'
early
X
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
)

//go:embed msg.txt
var s string

//go:embed msg.txt
var b []byte

//go:embed msg.txt
var f embed.FS

var (
	counter = 7
	label   = "plain"
	//go:embed msg.txt
	g string
	other = 3
)

func init() {
	fmt.Printf("init: s=%q b=%d g=%q\n", s, len(b), g)
}

func main() {
	fmt.Printf("main: s=%q b=%d g=%q\n", s, len(b), g)
	d, err := f.ReadFile("msg.txt")
	fmt.Printf("fs: %q %v\n", string(d), err)
	fmt.Println(counter, label, other)
}
X
run_prog "$C" main.go
exp='init: s="early\n" b=6 g="early\n"
main: s="early\n" b=6 g="early\n"
fs: "early\n" <nil>
7 plain 3'
expect_out "R2 embedded variables must hold their content in init() and at the start of main, and not be reset by variable initialization" "$exp"
exit 0
