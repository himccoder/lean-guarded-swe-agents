#!/bin/bash
# One V1 batch: balance check -> pull images -> gold/nop self-test -> agent (passed_workflow_1, offline,
# git sanitized) -> official-V1 grading (+ infra retry) -> remove images.
# usage: experiments/SWE_bench_pro/run_v1_batch.sh <dataset_dir> <out_dir>
set -u
cd "$(dirname "$0")/../.."
PY=.venv/bin/python; DATA=$1; OUT=$2; mkdir -p "$OUT"
log(){ echo "$(date '+%m-%d %H:%M') [$(basename $OUT)] $*"; }
BAL=$(curl -s https://api.deepseek.com/user/balance -H "Authorization: Bearer $(sed -E 's/^[^=]*=[[:space:]]*//; s/["'\'']//g' .env | head -1)" \
      | $PY -c "import json,sys;print(json.load(sys.stdin)['balance_infos'][0]['total_balance'])" 2>/dev/null || echo 0)
log "DeepSeek balance \$$BAL"
if ! $PY -c "import sys;sys.exit(0 if float('$BAL')>=3 else 1)"; then log "STOP: balance < \$3"; exit 2; fi
IMGS=$($PY -c "import pandas as pd;print('\n'.join(pd.read_parquet('$DATA/test.parquet').docker_image))")
log "pulling images"
for img in $IMGS; do docker pull -q --platform linux/amd64 "$img" >/dev/null 2>&1 || log "PULL FAILED $img"; done
log "self-test: gold"
$PY experiments/SWE_bench_pro/evaluate_v1.py --gold --dataset $DATA --max-workers 3 --out $OUT/selftest_gold.json > $OUT/selftest_gold.log 2>&1
G=$($PY -c "import json;print(json.load(open('$OUT/selftest_gold.json'))['summary']['resolved'])"); log "gold resolved: $G/24"
IDS6=$($PY -c "import json;print(' '.join(json.load(open('$DATA/instance_ids.json'))[::4]))")
$PY experiments/SWE_bench_pro/evaluate_v1.py --nop --dataset $DATA --instance-ids $IDS6 --max-workers 3 --out $OUT/selftest_nop.json > $OUT/selftest_nop.log 2>&1
log "nop resolved (must be 0): $($PY -c "import json;print(json.load(open('$OUT/selftest_nop.json'))['summary']['resolved'])")/6"
if [ "$G" -lt 14 ]; then log "GATE FAILED: gold < 14/24 -> grader problem, not running agent"; exit 1; fi
log "agent"
PRO_TASK_BUDGET_SEC=3000 $PY -u experiments/SWE_bench_pro/run.py --workflow-file experiments/SWE_bench_pro/passed_workflow_1.yaml \
  --model deepseek/deepseek-flash --dataset $DATA --split test --no-exclude --max-parallel 4 --save-logs --resume \
  --output-dir $OUT --per-instance-timeout-sec 3600 --idle-timeout-sec 1800 >> $OUT/run.log 2>&1
log "grading (official V1)"
$PY experiments/SWE_bench_pro/evaluate_v1.py --predictions $OUT/predictions.jsonl --dataset $DATA --max-workers 3 --out $OUT/eval_v1.json > $OUT/eval_v1.log 2>&1
log "agent resolved: $($PY -c "import json;print(json.load(open('$OUT/eval_v1.json'))['summary']['resolved'])")/24"
for img in $IMGS; do docker rmi -f "$img" >/dev/null 2>&1; done
log "BATCH_DONE"
