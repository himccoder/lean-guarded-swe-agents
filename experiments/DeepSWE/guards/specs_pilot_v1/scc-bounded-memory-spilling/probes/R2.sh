#!/bin/bash
# R2: --bounded-memory without --bounded-memory-dir is rejected (non-zero exit).
. /guard/probes/lib.sh; need_scc
mktree tr
run ok --bounded-memory --bounded-memory-dir "$T/spill" --bounded-memory-max-in-memory-files 5 --format-multi "json:stdout" tr
no_unknown_flag ok
run b --bounded-memory --bounded-memory-max-in-memory-files 5 --format-multi "json:stdout" tr
no_unknown_flag b
if [ "$RC" -eq 0 ]; then
  echo "scc --bounded-memory --bounded-memory-max-in-memory-files 5 --format-multi json:stdout <dir> (no --bounded-memory-dir) exited 0; expected a non-zero exit because --bounded-memory-dir is required when --bounded-memory is enabled"
  exit 1
fi
exit 0
