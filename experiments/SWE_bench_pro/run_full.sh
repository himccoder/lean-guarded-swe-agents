#!/bin/bash
# Full SWE-bench Pro V2 baseline under the official locked protocol:
#   * agent sandbox has NO network (docker_client.py: --network none)
#   * 50-min agent budget per task; the partial patch is still graded (instance.py)
#   * task text = official v2 instruction.md (prepare_subset.py)
#   * grading = official v2/tasks/<id>/tests/test.sh on a FRESH container (evaluate.py, patch replay)
#
# Tasks run in a fixed random order (seed 0), so the running total after any number
# of batches is an unbiased estimate of the full-set score. Each batch goes
# agent run -> grade -> delete that batch's images (disk). Resumable: rerun the same
# command; finished tasks and graded batches are skipped.
#
# usage: experiments/SWE_bench_pro/run_full.sh [dataset_dir] [output_dir] [batch_size] [parallel]
set -u
cd "$(dirname "$0")/../.."
DATA=${1:-data/SWE_bench_pro_v2_full}; OUT=${2:-tmp/runs/pro_v2_full_baseline}; B=${3:-24}; P=${4:-4}
PY=.venv/bin/python
export PRO_TASK_BUDGET_SEC=${PRO_TASK_BUDGET_SEC:-3000}
mkdir -p "$OUT/_batches"
IDS=($($PY -c "import json,random;i=sorted(json.load(open('$DATA/instance_ids.json')));random.Random(0).shuffle(i);print(' '.join(i))"))
N=${#IDS[@]}
echo "$(date '+%m-%d %H:%M') full run: $N tasks, batches of $B, parallel=$P, budget=${PRO_TASK_BUDGET_SEC}s"

for ((s=0; s<N; s+=B)); do
  k=$((s/B+1)); BATCH=("${IDS[@]:s:B}")
  RES="$OUT/_batches/eval_batch$k.json"
  if [ -f "$RES" ]; then continue; fi
  # stop cleanly (rather than corrupt a batch) if the API balance can't cover one batch (~$2.2)
  BAL=$(curl -s https://api.deepseek.com/user/balance -H "Authorization: Bearer $(sed -E 's/^[^=]*=[[:space:]]*//; s/["'\'']//g' .env | head -1)" \
        | $PY -c "import json,sys;print(json.load(sys.stdin)['balance_infos'][0]['total_balance'])" 2>/dev/null || echo 0)
  if ! $PY -c "import sys;sys.exit(0 if float('$BAL')>=${MIN_BALANCE_USD:-3} else 1)"; then
    echo "$(date '+%m-%d %H:%M') STOPPING before batch $k: DeepSeek balance \$$BAL < \$${MIN_BALANCE_USD:-3}. Top up and rerun to resume."
    exit 2
  fi
  echo "$(date '+%m-%d %H:%M') batch $k: balance \$$BAL"
  echo "$(date '+%m-%d %H:%M') batch $k/$(( (N+B-1)/B )): agent on ${#BATCH[@]} tasks"
  $PY -u experiments/SWE_bench_pro/run.py --workflow-file experiments/SWE_bench_pro/passed_workflow_1.yaml \
    --model deepseek/deepseek-flash --dataset "$DATA" --split test --no-exclude \
    --max-parallel "$P" --save-logs --resume --output-dir "$OUT" \
    --per-instance-timeout-sec $((PRO_TASK_BUDGET_SEC + 600)) --idle-timeout-sec 1800 \
    --instance-ids "${BATCH[@]}" >> "$OUT/_batches/run.log" 2>&1
  echo "$(date '+%m-%d %H:%M') batch $k: grading (official V2 verifier)"
  $PY experiments/SWE_bench_pro/evaluate.py --predictions "$OUT/predictions.jsonl" --dataset "$DATA" \
    --instance-ids "${BATCH[@]}" --max-workers 3 --timeout 3600 --out "$RES.tmp" > "$OUT/_batches/eval_batch$k.log" 2>&1
  # one retry for infrastructure failures (container/timeout), as the official gate does
  RETRY=($($PY -c "import json;r=json.load(open('$RES.tmp'))['results'];print(' '.join(i for i,v in r.items() if v['status'] in ('TIMEOUT','NO_STATUS','ERROR')))"))
  if [ ${#RETRY[@]} -gt 0 ]; then
    echo "$(date '+%m-%d %H:%M') batch $k: re-grading ${#RETRY[@]} infra failures"
    $PY experiments/SWE_bench_pro/evaluate.py --predictions "$OUT/predictions.jsonl" --dataset "$DATA" \
      --instance-ids "${RETRY[@]}" --max-workers 3 --timeout 3600 --out "$RES.retry" >> "$OUT/_batches/eval_batch$k.log" 2>&1
    $PY -c "import json;a=json.load(open('$RES.tmp'));b=json.load(open('$RES.retry'));a['results'].update(b['results']);json.dump(a,open('$RES.tmp','w'),indent=2)"
  fi
  mv "$RES.tmp" "$RES"
  for iid in "${BATCH[@]}"; do
    img=$($PY -c "import pandas as pd;d=pd.read_parquet('$DATA/test.parquet');print(d[d.instance_id=='$iid'].docker_image.iloc[0])")
    docker rmi -f "$img" >/dev/null 2>&1
  done
  $PY - "$OUT" <<'EOF'
import json, glob, sys
r = {}
for f in glob.glob(f"{sys.argv[1]}/_batches/eval_batch*.json"):
    r.update(json.load(open(f))["results"])
n = sum(v["resolved"] for v in r.values())
print(f"   running total: {n}/{len(r)} = {n/max(1,len(r)):.1%}")
EOF
  echo "$(date '+%m-%d %H:%M') batch $k done, host free: $(df -h ~ | tail -1 | awk '{print $4}')"
done

$PY experiments/SWE_bench_pro/summarize.py "$OUT" "$DATA"
echo FULL_RUN_DONE
