#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PTwo "Missing1" "unknown symbol \"Missing1\" in current package"
expect pos.go PTwo "strings.Nope2" "\"Nope2\" not found in package \"strings\""
noexpect neg.go NMeth
noexpect neg.go NType
finish
