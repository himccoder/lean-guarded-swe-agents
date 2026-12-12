#!/bin/bash
# V1 reproduction on dev24: harness self-test (gold + nop) -> agent (same passed_workflow_1 as the
# V2 baseline; V1 task text + V1 images, git history sanitized in the agent sandbox) -> official-V1 grading.
set -u
cd "$(dirname "$0")/../.."
PY=.venv/bin/python; DATA=data/SWE_bench_pro_v1_dev24; OUT=tmp/runs/pro_v1_dev24_baseline; mkdir -p "$OUT"
log(){ echo "$(date '+%m-%d %H:%M') $*"; }
log "pulling V1 images"
$PY -c "import pandas as pd;print('\n'.join(pd.read_parquet('$DATA/test.parquet').docker_image))" | while read -r img; do
  docker pull -q --platform linux/amd64 "$img" >/dev/null 2>&1 || log "PULL FAILED $img"; done
log "self-test: gold patches"
$PY experiments/SWE_bench_pro/evaluate_v1.py --gold --dataset $DATA --max-workers 3 --out $OUT/selftest_gold.json > $OUT/selftest_gold.log 2>&1
G=$($PY -c "import json;print(json.load(open('$OUT/selftest_gold.json'))['summary']['resolved'])")
log "gold resolved: $G/24"
IDS6=$($PY -c "import json;print(' '.join(json.load(open('$DATA/instance_ids.json'))[::4]))")
$PY experiments/SWE_bench_pro/evaluate_v1.py --nop --dataset $DATA --instance-ids $IDS6 --max-workers 3 --out $OUT/selftest_nop.json > $OUT/selftest_nop.log 2>&1
log "nop resolved (must be 0): $($PY -c "import json;print(json.load(open('$OUT/selftest_nop.json'))['summary']['resolved'])")/6"
if [ "$G" -lt 20 ]; then log "GATE FAILED: gold < 20/24, not running the agent"; echo V1_DONE; exit 1; fi
log "agent: passed_workflow_1 on V1 dev24"
PRO_TASK_BUDGET_SEC=3000 $PY -u experiments/SWE_bench_pro/run.py --workflow-file experiments/SWE_bench_pro/passed_workflow_1.yaml \
  --model deepseek/deepseek-flash --dataset $DATA --split test --no-exclude --max-parallel 4 --save-logs --resume \
  --output-dir $OUT --per-instance-timeout-sec 3600 --idle-timeout-sec 1800 >> $OUT/run.log 2>&1
log "grading (official V1)"
$PY experiments/SWE_bench_pro/evaluate_v1.py --predictions $OUT/predictions.jsonl --dataset $DATA --max-workers 3 --out $OUT/eval_v1.json > $OUT/eval_v1.log 2>&1
$PY - <<'PY'
import json,glob
a=json.load(open('tmp/runs/pro_v1_dev24_baseline/eval_v1.json'))['results']
g=json.load(open('tmp/runs/pro_v1_dev24_baseline/selftest_gold.json'))['results']
b={}
for f in glob.glob('tmp/runs/pro_v2_full_baseline/_batches/eval_batch*.json'): b.update(json.load(open(f))['results'])
ok=[i for i in a if g[i]['resolved']]
print(f"V1 agent: {sum(v['resolved'] for v in a.values())}/{len(a)}  (on gold-valid tasks: {sum(a[i]['resolved'] for i in ok)}/{len(ok)})   V2 baseline same tasks: {sum(b[i]['resolved'] for i in a)}/{len(a)}")
for i,v in sorted(a.items()): print(f"  {'OK ' if v['resolved'] else 'XX '} {i[:75]} {v['status']} gold={'ok' if g[i]['resolved'] else 'BROKEN'} f2p_failed={len(v.get('f2p_failed',[]))}/{v.get('n_f2p','?')} p2p_failed={len(v.get('p2p_failed',[]))}")
PY
echo V1_DONE
