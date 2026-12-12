#!/bin/bash
# Grader self-test for a DeepSWE subset on this machine:
#   oracle (reference solution) should score 1 on every task,
#   nop (no change) should score 0 on every task.
# Tasks whose oracle fails here (e.g. OOM or slowness under amd64 emulation) must be
# dropped from or replaced in the subset before agent runs.
#
# Usage: experiments/DeepSWE/run_selftest.sh <subset.txt> <tag> [concurrency]
#   e.g. experiments/DeepSWE/run_selftest.sh experiments/DeepSWE/subsets/dev24.txt dev24 2
set -uo pipefail
cd "$(dirname "$0")/../.."

SUBSET=$1
TAG=$2
CONC=${3:-2}
PIER=.venv-pier/bin/pier
PY=.venv-pier/bin/python
OUT=tmp/runs/deepswe

INCLUDES=()
while read -r t; do [ -n "$t" ] && INCLUDES+=(-i "$t"); done < "$SUBSET"
echo "[$(date)] self-test on $(( ${#INCLUDES[@]} / 2 )) tasks from $SUBSET, concurrency $CONC"

for AGENT in oracle nop; do
  JOB=selftest_${TAG}_${AGENT}
  echo "[$(date)] === $AGENT -> $OUT/$JOB"
  $PIER run -p data/deep-swe/tasks "${INCLUDES[@]}" --agent "$AGENT" -n "$CONC" -y -q \
    -o "$OUT" --job-name "$JOB"
  echo "[$(date)] $AGENT exit=$?"
  $PY -I experiments/DeepSWE/summarize.py "$OUT/$JOB" --subset "$SUBSET"
done
echo "[$(date)] SELFTEST_DONE"
