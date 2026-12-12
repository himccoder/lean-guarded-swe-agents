#!/bin/bash
# R0: smoke. Simplest examples: //go:embed into a string and into an embed.FS.
. /guard/probes/lib.sh
if [ ! -x "$H" ]; then
  echo "the interpreter does not build: $(head -c 700 "$GUARD_SHARED/build.log" | head -6)"; exit 1
fi
newcase r0
w hello.txt <<'X'
hello embed
X
w main.go <<'X'
package main

import (
	"embed"
	"fmt"
)

//go:embed hello.txt
var s string

//go:embed hello.txt
var fsys embed.FS

func main() {
	fmt.Printf("%q\n", s)
	b, err := fsys.ReadFile("hello.txt")
	fmt.Printf("%q %v\n", string(b), err)
}
X
run_prog "$C" main.go
exp='"hello embed\n"
"hello embed\n" <nil>'
if [ $RC -ne 0 ]; then echo "R0 simplest //go:embed example (string and embed.FS via import \"embed\") failed to run: $ERR"; exit 1; fi
if [ "$OUT" != "$exp" ]; then echo "R0 output differs. expected:"; echo "$exp"; echo "observed:"; echo "$OUT" | head -6; exit 1; fi
exit 0
expect_out "R0 //go:embed into string and embed.FS" "$exp"
exit 0
