#!/bin/bash
# R4: --bounded-memory-max-in-memory-files must be > 0: values 0 and -1 are rejected (non-zero exit).
. /guard/probes/lib.sh; need_scc
mktree tr
run ok --bounded-memory --bounded-memory-dir "$T/spill" --bounded-memory-max-in-memory-files 5 --format-multi "json:stdout" tr
no_unknown_flag ok
for v in 0 -1; do
  run b$v --bounded-memory --bounded-memory-dir "$T/spill$v" --bounded-memory-max-in-memory-files="$v" --format-multi "json:stdout" tr
  no_unknown_flag b$v
  if [ "$RC" -eq 0 ]; then
    echo "scc --bounded-memory --bounded-memory-dir <dir> --bounded-memory-max-in-memory-files=$v --format-multi json:stdout <dir> exited 0; expected a non-zero exit (the max must be > 0)"
    exit 1
  fi
done
exit 0
