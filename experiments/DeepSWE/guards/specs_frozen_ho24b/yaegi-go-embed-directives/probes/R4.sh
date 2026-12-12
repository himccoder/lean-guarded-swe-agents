#!/bin/bash
# R4: for string and []byte, patterns must resolve to exactly one file (error otherwise); exactly one is fine.
. /guard/probes/lib.sh; need_harness
n=0
try() { # TYPE PATTERNLINE EXPECT(ok|err)
  n=$((n+1)); newcase r4_$n
  w a.txt <<'X'
AAA
X
  w b.txt <<'X'
BBB
X
  w c.dat <<'X'
CCC
X
  w main.go <<X
package main

import "fmt"

//go:embed $2
var v $1

func main() { fmt.Printf("%q\n", string(v)) }
X
  run_prog "$C" main.go
  if [ "$3" = ok ]; then expect_out "R4 $1 with pattern '$2' (exactly one file)" "$4"
  else expect_err "R4 $1 with '//go:embed $2' (matches two files, must be an error)"; fi
}
try string '*.txt' err
try '[]byte' '*.txt' err
try string 'a.txt b.txt' err
try '[]byte' 'a.txt b.txt' err
try string '*.dat' ok '"CCC\n"'
try '[]byte' '*.dat' ok '"CCC\n"'
try string 'a.txt' ok '"AAA\n"'
exit 0
