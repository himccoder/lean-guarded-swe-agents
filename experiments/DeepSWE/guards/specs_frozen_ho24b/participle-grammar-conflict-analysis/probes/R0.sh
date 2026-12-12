#!/bin/bash
. /guard/probes/lib.sh
ZG_R0=1
# the plain (untagged) tree must still build, and the tagged tree must build
if ! zg_build_ok plain; then echo "go build ./... (without tags) failed:"; head -n 5 "$GUARD_SHARED/build_plain.err"; exit 1; fi
zg_gate tag
zg_go R0 R0 analyze
zg_report 1
