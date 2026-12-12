#!/bin/bash
# R10: existing behavior preserved: ordinary vars (with and without initializers, in groups next to embedded
# ones, after other comments) behave as before; embedded vars are ordinary variables afterwards.
. /guard/probes/lib.sh; need_harness
newcase r10
w e.txt <<'X'
E
X
w main.go <<'X'
package main

import "fmt"

var (
	a = 1
	b string
	// just a comment, then a generate directive
	//go:generate echo hi
	c = []int{1, 2, 3}
	//go:embed e.txt
	e string
	d, g = "x", 2.5
	h map[string]int
)

var plain string
var withInit = "init-value"

func main() {
	fmt.Printf("%d %q %v %q %v %d\n", a, b, c, d, g, len(h))
	fmt.Printf("%q %q %q\n", plain, withInit, e)
	e = e + "!"
	h = map[string]int{"k": 1}
	fmt.Printf("%q %v\n", e, h)
}
X
run_prog "$C" main.go
exp='1 "" [1 2 3] "x" 2.5 0
"" "init-value" "E\n"
"E\n!" map[k:1]'
expect_out "R10 ordinary variables around embedded ones, and reassigning an embedded variable" "$exp"
exit 0
