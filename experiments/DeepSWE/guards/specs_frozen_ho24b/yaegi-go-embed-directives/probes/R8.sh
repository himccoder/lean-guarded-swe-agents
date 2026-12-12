#!/bin/bash
# R8: embed.FS implements fs.FS, fs.ReadFileFS, fs.ReadDirFS; ReadDir sorted by name; opened directories
# implement fs.ReadDirFile.
. /guard/probes/lib.sh; need_harness
newcase r8
for f in b.txt a.txt c.txt B.txt dir/z.txt dir/m.txt dir/a.txt sub/x; do
  printf 'content of %s\n' "$f" | w "$f"
done
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
	"io"
	"io/fs"
)

//go:embed c.txt b.txt dir
//go:embed sub a.txt B.txt
var f embed.FS

func names(es []fs.DirEntry) []string {
	var l []string
	for _, e := range es {
		if e.IsDir() {
			l = append(l, e.Name()+"/")
		} else {
			l = append(l, e.Name())
		}
	}
	return l
}

func main() {
	var a any = f
	_, ok1 := a.(fs.FS)
	_, ok2 := a.(fs.ReadFileFS)
	_, ok3 := a.(fs.ReadDirFS)
	fmt.Println("fs.FS", ok1, "ReadFileFS", ok2, "ReadDirFS", ok3)

	es, err := f.ReadDir(".")
	fmt.Println("ReadDir(.)", names(es), err)
	es, err = f.ReadDir("dir")
	fmt.Println("ReadDir(dir)", names(es), err)
	es, err = fs.ReadDir(f, ".")
	fmt.Println("fs.ReadDir(.)", names(es), err)

	d, err := f.Open("dir")
	fmt.Println("open dir err", err)
	rd, ok := d.(fs.ReadDirFile)
	fmt.Println("ReadDirFile", ok)
	if ok {
		es, err := rd.ReadDir(-1)
		fmt.Println("dirfile ReadDir(-1)", names(es), err)
	}
	d.Close()

	r, err := f.Open("b.txt")
	fmt.Println("open file err", err)
	data, err := io.ReadAll(r)
	fmt.Printf("%q %v\n", string(data), err)
	st, err := r.Stat()
	fmt.Println(st.Name(), st.Size(), st.IsDir(), err)
	r.Close()

	_, err = f.Open("nope.txt")
	fmt.Println("open missing is error:", err != nil)
	_, err = f.ReadFile("nope.txt")
	fmt.Println("readfile missing is error:", err != nil)
}
X
run_prog "$C" main.go
exp='fs.FS true ReadFileFS true ReadDirFS true
ReadDir(.) [B.txt a.txt b.txt c.txt dir/ sub/] <nil>
ReadDir(dir) [a.txt m.txt z.txt] <nil>
fs.ReadDir(.) [B.txt a.txt b.txt c.txt dir/ sub/] <nil>
open dir err <nil>
ReadDirFile true
dirfile ReadDir(-1) [a.txt m.txt z.txt] <nil>
open file err <nil>
"content of b.txt\n" <nil>
b.txt 17 false <nil>
open missing is error: true
readfile missing is error: true'
expect_out "R8 embed.FS interfaces, sorted ReadDir (names B.txt < a.txt in byte order), directory files" "$exp"
exit 0
