#!/bin/bash
source /guard/probes/lib.sh
run_gc
noexpect neg.go NDot
noexpect neg.go NAlias
noexpect neg.go NQualified
noexpect neg.go NLocal
finish
