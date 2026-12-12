#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PStdMissing "strings.Nope" "\"Nope\" not found in package \"strings\""
expect pos.go PAliasMissing "bb.Nope" "\"Nope\" not found in package \"bb\""
finish
