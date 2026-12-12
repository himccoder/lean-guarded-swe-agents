#!/bin/bash
# R0 (smoke): a build failure is a violation here (spec v2: R0 exits 1 when the feature does not compile);
# every other probe exits 2 in that case (lib.sh). Added by the orchestrator 12-09 after the writer finished.
if [ ! -x "$GUARD_SHARED/anko" ]; then
  echo "the anko CLI does not build from your working tree; build output (last lines):"
  tail -5 "$GUARD_SHARED/build.log" 2>/dev/null
  exit 1
fi
source /guard/probes/lib.sh
run_script 'func f(a, b = 2) { return a + b }
println(f(1))
println(f(1, 5))'
expect_out '3
6' 'func f(a, b = 2) { return a + b }; f(1) and f(1, 5)'
exit 0
