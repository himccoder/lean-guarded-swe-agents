#!/bin/bash
# R3: --bounded-memory without --bounded-memory-max-in-memory-files is rejected (non-zero exit).
. /guard/probes/lib.sh; need_scc
mktree tr
run ok --bounded-memory --bounded-memory-dir "$T/spill" --bounded-memory-max-in-memory-files 5 --format-multi "json:stdout" tr
no_unknown_flag ok
run b --bounded-memory --bounded-memory-dir "$T/spill2" --format-multi "json:stdout" tr
no_unknown_flag b
if [ "$RC" -eq 0 ]; then
  echo "scc --bounded-memory --bounded-memory-dir <dir> --format-multi json:stdout <dir> (no --bounded-memory-max-in-memory-files) exited 0; expected a non-zero exit because the max is required when --bounded-memory is enabled"
  exit 1
fi
exit 0
