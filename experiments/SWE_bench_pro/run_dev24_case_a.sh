#!/bin/bash
# Case study (a): single-agent 50-turn workflow on the dev24 subset, then official V2 grading.
# usage: experiments/SWE_bench_pro/run_dev24_case_a.sh [wait_pid]
set -u
cd "$(dirname "$0")/../.."
PY=.venv/bin/python; DATA=data/SWE_bench_pro_dev24; OUT=tmp/runs/pro_dev24_single50
[ -n "${1:-}" ] && while kill -0 "$1" 2>/dev/null; do sleep 30; done
export PRO_TASK_BUDGET_SEC=3000
echo "$(date '+%m-%d %H:%M') agent on dev24 (single_agent_50)"
$PY -u experiments/SWE_bench_pro/run.py --workflow-file experiments/SWE_bench_pro/single_agent_50.yaml \
  --model deepseek/deepseek-flash --dataset "$DATA" --split test --no-exclude --max-parallel 4 --save-logs --resume \
  --output-dir "$OUT" --per-instance-timeout-sec 3600 --idle-timeout-sec 1800 >> "$OUT/run.log" 2>&1
echo "$(date '+%m-%d %H:%M') grading"
$PY experiments/SWE_bench_pro/evaluate.py --predictions "$OUT/predictions.jsonl" --dataset "$DATA" \
  --max-workers 3 --timeout 3600 --out "$OUT/eval.json" > "$OUT/eval.log" 2>&1
$PY - <<'PY'
import json,glob
a=json.load(open('tmp/runs/pro_dev24_single50/eval.json'))['results']
b={}
for f in glob.glob('tmp/runs/pro_v2_full_baseline/_batches/eval_batch*.json'): b.update(json.load(open(f))['results'])
print(f"single_agent_50: {sum(v['resolved'] for v in a.values())}/{len(a)}   baseline workflow on same tasks: {sum(b[i]['resolved'] for i in a)}/{len(a)}")
for i,v in sorted(a.items()):
    if v['resolved']!=b[i]['resolved']: print('  differs:',i[:70],'single=',v['resolved'],'baseline=',b[i]['resolved'],v.get('status'))
PY
# free disk: remove this subset's task images (re-pullable from ghcr)
$PY -c "import pandas as pd;print('\n'.join(pd.read_parquet('$DATA/test.parquet').docker_image))" | xargs -n1 docker rmi -f >/dev/null 2>&1
echo CASE_A_DONE
