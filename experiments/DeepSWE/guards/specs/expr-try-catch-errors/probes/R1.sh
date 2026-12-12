#!/bin/bash
# R1: see spec.json. Cases in probes/cases/R1.json; each runs in 'env' mode
# (expr.Compile with expr.Env) and 'eval' mode (expr.Compile without env, like expr.Eval).
source /guard/probes/lib.sh
run_cases /guard/probes/cases/R1.json
