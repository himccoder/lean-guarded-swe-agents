#!/bin/bash
# R9: ReadFile returns an independent copy on every call.
. /guard/probes/lib.sh; need_harness
newcase r9
w k.txt <<'X'
original
X
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
)

//go:embed k.txt
var f embed.FS

func main() {
	b1, _ := f.ReadFile("k.txt")
	for i := range b1 {
		b1[i] = 'X'
	}
	b2, _ := f.ReadFile("k.txt")
	fmt.Printf("%q\n", string(b2))
	b2[0] = 'Z'
	b3, _ := f.ReadFile("k.txt")
	fmt.Printf("%q %q\n", string(b1[:3]), string(b3))
	b3 = append(b3[:2], 'Q')
	b4, _ := f.ReadFile("k.txt")
	fmt.Printf("%q\n", string(b4))
}
X
run_prog "$C" main.go
exp='"original\n"
"XXX" "original\n"
"original\n"'
expect_out "R9 ReadFile must return a fresh copy each call (mutating a returned slice must not affect later reads)" "$exp"
exit 0
