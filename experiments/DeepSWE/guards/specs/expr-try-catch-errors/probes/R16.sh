#!/bin/bash
# R16: see spec.json. Cases in probes/cases/R16.json; each runs in 'env' mode
# (expr.Compile with expr.Env) and 'eval' mode (expr.Compile without env, like expr.Eval).
source /guard/probes/lib.sh
run_cases /guard/probes/cases/R16.json
