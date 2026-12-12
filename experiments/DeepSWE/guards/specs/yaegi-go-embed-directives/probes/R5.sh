#!/bin/bash
# R5: patterns: space-separated globs on one line, several lines combine, path.Match syntax, directory = whole tree.
. /guard/probes/lib.sh; need_harness
newcase r5
for f in x1.txt x2.txt y1.txt z.md d/in.txt d/deep/leaf.txt d/deep/leaf.md e/only.go; do
  printf '%s\n' "$f" | w "$f"
done
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
	"io/fs"
)

//go:embed x1.txt z.md
var oneLine embed.FS

//go:embed x1.txt
//go:embed y1.txt
//go:embed z.md
var multiLine embed.FS

//go:embed x?.txt
var question embed.FS

//go:embed [xy]1.txt
var charClass embed.FS

//go:embed *.txt
var star embed.FS

//go:embed d
var tree embed.FS

//go:embed d/*.txt e
var mixed embed.FS

//go:embed x1.txt d/deep
//go:embed z.md
var combo embed.FS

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
	fmt.Println("oneLine", list(oneLine))
	fmt.Println("multiLine", list(multiLine))
	fmt.Println("question", list(question))
	fmt.Println("charClass", list(charClass))
	fmt.Println("star", list(star))
	fmt.Println("tree", list(tree))
	fmt.Println("mixed", list(mixed))
	fmt.Println("combo", list(combo))
}
X
run_prog "$C" main.go
exp='oneLine [x1.txt z.md]
multiLine [x1.txt y1.txt z.md]
question [x1.txt x2.txt]
charClass [x1.txt y1.txt]
star [x1.txt x2.txt y1.txt]
tree [d/deep/leaf.md d/deep/leaf.txt d/in.txt]
mixed [d/in.txt e/only.go]
combo [d/deep/leaf.md d/deep/leaf.txt x1.txt z.md]'
expect_out "R5 pattern handling (WalkDir listing of each embed.FS; sorted by path)" "$exp"
exit 0
