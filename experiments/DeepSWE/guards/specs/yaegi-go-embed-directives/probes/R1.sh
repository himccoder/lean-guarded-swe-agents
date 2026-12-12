#!/bin/bash
# R1: standalone and grouped forms, all three target types, files resolved relative to the source file's dir
# in the interpreter's source filesystem.
. /guard/probes/lib.sh; need_harness
newcase r1
w top.txt <<'X'
WRONG: from root dir
X
w app/top.txt <<'X'
right-top
X
printf 'a\000b\377\n' > "$C/app/bin.dat"
w app/data/one.txt <<'X'
one
X
w app/data/two.txt <<'X'
two
X
w app/main.go <<'X'
package main

import (
	"embed"
	"fmt"
	"io/fs"
)

//go:embed top.txt
var s1 string

//go:embed bin.dat
var b1 []byte

//go:embed data
var f1 embed.FS

var (
	//go:embed top.txt
	s2 string

	//go:embed bin.dat
	b2 []byte

	//go:embed data/one.txt data/two.txt
	f2 embed.FS
)

func main() {
	fmt.Printf("s1=%q\n", s1)
	fmt.Printf("b1=%v\n", b1)
	x, err := f1.ReadFile("data/two.txt")
	fmt.Printf("f1=%q %v\n", string(x), err)
	fmt.Printf("s2=%q\n", s2)
	fmt.Printf("b2=%v\n", b2)
	var names []string
	fs.WalkDir(f2, ".", func(p string, d fs.DirEntry, e error) error {
		if !d.IsDir() {
			names = append(names, p)
		}
		return nil
	})
	fmt.Println("f2=", names)
}
X
run_prog "$C" app/main.go
exp='s1="right-top\n"
b1=[97 0 98 255 10]
f1="two\n" <nil>
s2="right-top\n"
b2=[97 0 98 255 10]
f2= [data/one.txt data/two.txt]'
expect_out "R1 standalone and grouped directives (files next to app/main.go, content must be byte-exact)" "$exp"
exit 0
