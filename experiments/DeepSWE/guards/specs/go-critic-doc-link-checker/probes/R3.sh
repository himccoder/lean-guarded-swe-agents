#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PUnknown "Missing" "unknown symbol \"Missing\" in current package"
expect pos.go PMethodDoc "Missing" "unknown symbol \"Missing\" in current package"
expect pos.go PTypeDoc "Missing" "unknown symbol \"Missing\" in current package"
expect pos.go PFieldDoc "Missing" "unknown symbol \"Missing\" in current package"
expect pos.go PVarDoc "Missing" "unknown symbol \"Missing\" in current package"
expect pos.go PConstDoc "Missing" "unknown symbol \"Missing\" in current package"
finish
