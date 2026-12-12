#!/bin/bash
# R7: a pattern matching no files produces an error (all three target types).
. /guard/probes/lib.sh; need_harness
n=0
mk() { # TYPE PATTERN
  w main.go <<X
package main

import (
	"embed"
	"fmt"
)

var _ embed.FS

//go:embed $2
var v $1

func main() { fmt.Println("ran") }
X
}
try() { # TYPE PATTERN
  n=$((n+1)); newcase r7_$n
  w present.txt <<'X'
here
X
  # precondition: the same declaration with a matching pattern runs
  if [ "$1" = embed.FS ]; then good=present.txt; else good=present.txt; fi
  mk "$1" "$good"
  run_prog "$C" main.go
  if [ $RC -ne 0 ] || [ "$OUT" != "ran" ]; then echo "precondition failed: '//go:embed present.txt' into $1 did not run: $ERR"; exit 2; fi
  mk "$1" "$2"
  run_prog "$C" main.go
  expect_err "R7 $1 with '//go:embed $2' (matches no file, must be an error)"
}
try string 'missing.txt'
try '[]byte' 'missing.txt'
try embed.FS 'missing.txt'
try embed.FS '*.nomatch'
try embed.FS 'nodir'
exit 0
