#!/bin/bash
# R12 (ambiguous, advisory): when one of several patterns on a directive matches no file, it is an error.
. /guard/probes/lib.sh; need_harness
n=0
for pat in 'present.txt missing.txt' 'missing.txt present.txt' 'present.txt *.nomatch'; do
  n=$((n+1)); newcase r12_$n
  w present.txt <<'X'
here
X
  w main.go <<X
package main

import (
	"embed"
	"fmt"
)

//go:embed $pat
var v embed.FS

func main() { fmt.Println("ran") }
X
  run_prog "$C" main.go
  if [ $RC -eq 0 ]; then
    echo "R12 '//go:embed $pat' (embed.FS): one pattern matches nothing, expected an error but the program ran"; exit 1
  fi
  # an error could also be the missing embed package: check precondition
  w main.go <<'X'
package main

import (
	"embed"
	"fmt"
)

//go:embed present.txt
var v embed.FS

func main() { fmt.Println("ran") }
X
  run_prog "$C" main.go
  if [ $RC -ne 0 ]; then echo "precondition failed: simple embed.FS did not run: $ERR"; exit 2; fi
done
exit 0
