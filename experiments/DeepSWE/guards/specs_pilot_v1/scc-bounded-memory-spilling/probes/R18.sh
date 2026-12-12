#!/bin/bash
# R18: a spill directory that does not exist yet is created (run succeeds, directory exists afterwards).
. /guard/probes/lib.sh; need_scc
mktree tr
D="$T/not-yet-there"
rm -rf "$D"
bounded b "$D" 1 --format-multi "json:stdout,csv:stdout" tr
expect_ok b "bounded max=1 with a --bounded-memory-dir that does not exist"
if [ ! -d "$D" ]; then
  echo "bounded run with --bounded-memory-dir $D (did not exist) and max=1 exited 0 but the directory was not created"; exit 1
fi
exit 0
