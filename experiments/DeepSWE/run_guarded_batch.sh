#!/bin/bash
# Guarded arm on (part of) the held-out set, in batches, so the run can start while the remaining specs are written.
#
# Usage: experiments/DeepSWE/run_guarded_batch.sh <batch_name> <task> [<task> ...]
#   env: GUARD_POLICY (required; frozen before the first batch), CONC (default 2), SET (task set tag, default ho24),
#        SNAP (frozen spec dir, default experiments/DeepSWE/guards/specs_frozen_$SET)
#   A v2 spec ("version": 2) is ready only with mock_results.json showing MOCK PASS.
#
# For each task:
#   1. readiness: spec.json, base_results.json with every probe verdict OK, regression_base_passed.txt when the spec
#      has a regression script, and the linux guard_decide binary;
#   2. freeze: copy guards/specs/<task> to $SNAP/<task> (a task already frozen is never overwritten);
# then one Pier job tmp/runs/deepswe/ho24_dsflash_guard_<batch_name> with the SAME settings as ho24_dsflash_r1 and
# ho24_dsflash_control (effort max, 300 s call timeout, concurrency 2, 1 rejection), GUARD_MODE=guard.
set -uo pipefail
cd "$(dirname "$0")/../.."
BATCH=$1; shift
: "${GUARD_POLICY:?set GUARD_POLICY}"
SET=${SET:-ho24}
SNAP=${SNAP:-experiments/DeepSWE/guards/specs_frozen_${SET}}
PY=.venv-pier/bin/python
mkdir -p "$SNAP" tmp/runs/deepswe
LIST=tmp/runs/deepswe/${SET}_guard_${BATCH}.txt
: > "$LIST"
[ -x experiments/DeepSWE/guards/lean/build/guard_decide ] || { echo "no linux guard_decide"; exit 2; }
for t in "$@"; do
  src=experiments/DeepSWE/guards/specs/$t
  if ! $PY -I - "$src" <<'EOF'
import json, sys, pathlib
d = pathlib.Path(sys.argv[1])
spec = json.loads((d / "spec.json").read_text())
base = json.loads((d / "base_results.json").read_text())
bad = [k for k, v in base["probes"].items() if v.get("verdict") != "OK"]
probes = [r["id"] for r in spec["requirements"] if r.get("probe")]
missing = [p for p in probes if p not in base["probes"]]
reg = (spec.get("regression") or {}).get("script")
if bad or missing:
    sys.exit(f"{d.name}: probes not OK on base: {bad} missing: {missing}")
if reg and not (d / "regression_base_passed.txt").is_file():
    sys.exit(f"{d.name}: no regression_base_passed.txt")
if spec.get("version") == 2:
    m = d / "mock_results.json"
    if not m.is_file() or not json.loads(m.read_text()).get("pass"):
        sys.exit(f"{d.name}: v2 spec without a passing mock_results.json")
print(f"{d.name}: ready ({len(probes)} probes, regression {'yes' if reg else 'no'})")
EOF
  then echo "NOT READY: $t (skipped)"; continue; fi
  if [ ! -d "$SNAP/$t" ]; then cp -R "$src" "$SNAP/$t"; fi
  echo "$t" >> "$LIST"
done
N=$(wc -l < "$LIST" | tr -d ' ')
[ "$N" -gt 0 ] || { echo "no ready tasks"; exit 2; }
echo "[$(date)] batch $BATCH: $N tasks, policy $GUARD_POLICY, specs $SNAP"
JOB=${SET}_dsflash_guard_${BATCH}
nohup experiments/DeepSWE/watchdog.sh "$JOB" 1 >/dev/null 2>&1 &
GUARD_MODE=guard GUARD_POLICY=$GUARD_POLICY GUARD_MAX_REJECTIONS=1 \
  experiments/DeepSWE/run_agent.sh "$LIST" "$JOB" deepseek/deepseek-flash "${CONC:-2}" -- --ak "guard_specs=$PWD/$SNAP"
echo "[$(date)] GUARD_BATCH_DONE $BATCH"
