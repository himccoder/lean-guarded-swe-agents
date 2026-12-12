#!/bin/bash
# R20 (ambiguous, recommended reading): the whole spill directory is excluded, including a file that was already
# in it before the run (a Go source file placed in <scan>/spill is not counted).
. /guard/probes/lib.sh; need_scc
mktree tr; mktree tr3
FM="json:stdout,csv:stdout"
run u --format-multi "$FM" tr; ref_ok u "$FM"
mkdir -p "$T/tr3/spill"
block go 5 > "$T/tr3/spill/preexisting.go"
bounded b "$T/tr3/spill" 1 --format-multi "$FM" "$T/tr3"
expect_ok b "bounded max=1, spill dir (containing preexisting.go) inside the scanned directory"
same_bytes "$T/u.out" "$T/b.out" "spill dir <scan>/spill holding a pre-existing preexisting.go: the spill directory must be excluded from counting"
exit 0
