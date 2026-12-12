#!/bin/bash
# R3: embed in interpreted packages: a package loaded from a source directory (several files, embed in a
# non-entry file, GOPATH style) and a locally imported package; patterns are relative to each source file's dir.
. /guard/probes/lib.sh; need_harness
newcase r3
w main.go <<'X'
package main

import (
	"fmt"

	"foo/bar"
	"./localfoo"
)

func main() {
	fmt.Printf("bar: %q\n", bar.Text())
	fmt.Printf("bar files: %q\n", bar.Files())
	fmt.Printf("local: %q\n", localfoo.Text())
}
X
w main.txt <<'X'
WRONG: entry dir copy
X
w _pkg/src/foo/bar/bar.go <<'X'
package bar

func Text() string { return text }
X
w _pkg/src/foo/bar/extra.go <<'X'
package bar

import (
	"embed"
	"io/fs"
)

//go:embed text.txt
var text string

//go:embed assets
var assets embed.FS

func Files() []string {
	var l []string
	fs.WalkDir(assets, ".", func(p string, d fs.DirEntry, e error) error {
		if !d.IsDir() {
			l = append(l, p)
		}
		return nil
	})
	return l
}
X
w _pkg/src/foo/bar/text.txt <<'X'
text-in-bar
X
w _pkg/src/foo/bar/assets/a.txt <<'X'
a
X
w _pkg/src/foo/bar/assets/b.txt <<'X'
b
X
w text.txt <<'X'
WRONG: entry dir copy
X
w localfoo/foo.go <<'X'
package localfoo

import _ "embed"

//go:embed local.txt
var text string

func Text() string { return text }
X
w localfoo/local.txt <<'X'
text-in-localfoo
X
w local.txt <<'X'
WRONG: entry dir copy
X
run_prog "$C" main.go
exp='bar: "text-in-bar\n"
bar files: ["assets/a.txt" "assets/b.txt"]
local: "text-in-localfoo\n"'
expect_out "R3 embed inside imported interpreted packages (GOPATH package with two files, and ./local package)" "$exp"
exit 0
