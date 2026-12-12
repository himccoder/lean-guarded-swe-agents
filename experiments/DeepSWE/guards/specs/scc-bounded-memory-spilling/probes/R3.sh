#!/bin/bash
# R3: the mode is opt-in. Without --bounded-memory, single-format and --format-multi output (content, section
# ordering/concatenation, file destinations) is unchanged from the unmodified repo (golden files in probes/golden).
# csv-stream rows are compared ignoring their order among themselves (sorting them under --sort is allowed, R13).
. "$(dirname "$0")/lib.sh"
mkfixture fx
msgs=$(compare_golden G; compare_golden M)
n=$(printf '%s' "$msgs" | grep -c .)
if [ "$n" -gt 0 ]; then
  printf '%s\n' "$msgs" | head -3
  echo "($n output(s) changed WITHOUT --bounded-memory; the mode must be opt-in and leave existing output unchanged)"
  exit 1
fi
exit 0
