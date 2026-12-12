#!/bin/bash
source /guard/probes/lib.sh
run_gc
expect pos.go PEmbedMissing "Local.EMethodX" "type \"Local\" has no method or field \"EMethodX\""
noexpect neg.go NMembers
noexpect neg.go NEmbedded
finish
