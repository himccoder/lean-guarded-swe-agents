#!/bin/bash
source /guard/probes/lib.sh
run_gc
noexpect neg.go NBuiltin
finish
