#!/bin/bash
# R17 (ambiguous, recommended reading): when bounded mode must spill (max=1, 30 files, two formats), at least one
# non-empty regular file exists directly inside the spill directory after scc has exited.
. /guard/probes/lib.sh; need_scc
mktree tr
mkdir -p "$T/spill"
bounded b "$T/spill" 1 --format-multi "json:stdout,csv:stdout" tr
expect_ok b "bounded max=1 --format-multi json:stdout,csv:stdout on 30 files"
n=$(find "$T/spill" -mindepth 1 -maxdepth 1 -type f -size +0c | wc -l)
if [ "$n" -lt 1 ]; then
  echo "after a bounded run with --bounded-memory-max-in-memory-files 1 on 30 files, the spill directory has no non-empty regular file directly inside it (expected >=1 spill file kept until process exit); contents: $(cd "$T/spill" && find . -mindepth 1 | head -5 | tr '\n' ' ')"
  exit 1
fi
exit 0
