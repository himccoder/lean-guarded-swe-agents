#!/bin/bash
# R1: all four new flags are accepted together and a valid bounded --format-multi run exits 0.
. /guard/probes/lib.sh; need_scc
mktree tr
run b --bounded-memory --bounded-memory-dir "$T/spill" --bounded-memory-max-in-memory-files 5 --bounded-memory-stats \
  --format-multi "json:stdout" tr
expect_ok b "scc --bounded-memory --bounded-memory-dir <dir> --bounded-memory-max-in-memory-files 5 --bounded-memory-stats --format-multi json:stdout <dir>"
if [ ! -s "$T/b.out" ]; then
  echo "bounded run with all four flags exited 0 but printed nothing on stdout (expected the json:stdout output)"; exit 1
fi
exit 0
