#!/bin/bash
# Not a probe. Regenerates probes/golden/ on the UNMODIFIED repo:
#   run_in_task.py <task> -- 'bash /guard/probes/setup.sh && GUARD_TMP=$(mktemp -d) bash /guard/probes/gen_golden.sh /out/golden'
. "$(dirname "$0")/lib.sh"
run_golden G "$1"
run_golden M "$1"
rm -f "$1"/*.err "$1"/*.mode "$1"/*.args
for f in "$1"/*.rc; do [ "$(cat "$f")" = 0 ] || echo "NONZERO: $f"; done
rm -f "$1"/*.rc
ls -la "$1"
