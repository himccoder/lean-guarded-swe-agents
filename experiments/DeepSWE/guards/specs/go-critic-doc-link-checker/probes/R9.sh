#!/bin/bash
source /guard/probes/lib.sh
run_gc
noexpect neg.go NNotLinks
noexpect neg.go NURL
noexpect neg.go NCode
finish
