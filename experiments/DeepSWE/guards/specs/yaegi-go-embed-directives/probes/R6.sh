#!/bin/bash
# R6: files starting with '.' or '_' inside an embedded directory tree are excluded unless the all: prefix is used.
. /guard/probes/lib.sh; need_harness
newcase r6
for f in d/ok.txt d/.hidden d/_under.txt d/sub/ok2.txt d/sub/.h2 d/sub/_u2; do
  printf '%s\n' "$f" | w "$f"
done
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
	"io/fs"
)

//go:embed d
var plain embed.FS

//go:embed all:d
var all embed.FS

//go:embed all:d/sub d/ok.txt
var mixed embed.FS

func list(f embed.FS) []string {
	var l []string
	fs.WalkDir(f, ".", func(p string, d fs.DirEntry, e error) error {
		if !d.IsDir() {
			l = append(l, p)
		}
		return nil
	})
	return l
}

func main() {
	fmt.Println("plain", list(plain))
	fmt.Println("all", list(all))
	fmt.Println("mixed", list(mixed))
}
X
run_prog "$C" main.go
exp='plain [d/ok.txt d/sub/ok2.txt]
all [d/.hidden d/_under.txt d/ok.txt d/sub/.h2 d/sub/_u2 d/sub/ok2.txt]
mixed [d/ok.txt d/sub/.h2 d/sub/_u2 d/sub/ok2.txt]'
expect_out "R6 hidden ('.', '_') files in embedded directory trees: excluded by default, included with all:" "$exp"
exit 0
