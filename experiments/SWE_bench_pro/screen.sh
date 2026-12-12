#!/bin/bash
# Screen a dataset in batches to bound disk use: for each batch of N instances,
# run the agent -> evaluate -> delete that batch's Docker images.
# Resumable: completed instances are skipped (run.py --resume) and finished
# batches are skipped (their eval json exists).
#
# usage: experiments/SWE_bench_pro/screen.sh <dataset_dir> <output_dir> [batch_size] [parallel]
set -u
cd "$(dirname "$0")/../.."
DATA=$1; OUT=$2; B=${3:-20}; P=${4:-4}
PY=.venv/bin/python
mkdir -p "$OUT/_batches"
IDS=($($PY -c "import json;print(' '.join(json.load(open('$DATA/instance_ids.json'))))"))
N=${#IDS[@]}
echo "$(date +%H:%M) screening $N instances in batches of $B (parallel=$P)"

for ((s=0; s<N; s+=B)); do
  k=$((s/B+1)); BATCH=("${IDS[@]:s:B}")
  RES="$OUT/_batches/eval_batch$k.json"
  if [ -f "$RES" ]; then echo "$(date +%H:%M) batch $k already evaluated, skipping"; continue; fi
  echo "$(date +%H:%M) batch $k: agent run on ${#BATCH[@]} instances"
  $PY -u experiments/SWE_bench_pro/run.py --workflow-file experiments/SWE_bench_pro/passed_workflow_1.yaml \
    --model deepseek/deepseek-flash --dataset "$DATA" --split test --no-exclude \
    --max-parallel "$P" --save-logs --resume --output-dir "$OUT" \
    --instance-ids "${BATCH[@]}" >> "$OUT/_batches/run.log" 2>&1
  echo "$(date +%H:%M) batch $k: evaluating"
  $PY experiments/SWE_bench_pro/evaluate.py --predictions "$OUT/predictions.jsonl" --dataset "$DATA" \
    --instance-ids "${BATCH[@]}" --max-workers 3 --out "$RES" > "$OUT/_batches/eval_batch$k.log" 2>&1
  $PY -c "import json;s=json.load(open('$RES'))['summary'];print('$(date +%H:%M) batch $k result:',s['resolved'],'/',s['total'],'resolved')"
  # free disk: remove this batch's images (re-pullable in ~20s each)
  for iid in "${BATCH[@]}"; do
    img=$($PY -c "import pandas as pd;d=pd.read_parquet('$DATA/test.parquet');print(d[d.instance_id=='$iid'].docker_image.iloc[0])")
    docker rmi -f "$img" >/dev/null 2>&1
  done
  echo "$(date +%H:%M) batch $k: images removed, host free: $(df -h ~ | tail -1 | awk '{print $4}')"
done

# merge batch results
$PY - "$OUT" <<'EOF'
import json, glob, sys
out = sys.argv[1]; res = {}
for f in sorted(glob.glob(f"{out}/_batches/eval_batch*.json")):
    res.update(json.load(open(f))["results"])
n = sum(r["resolved"] for r in res.values())
summ = {"total": len(res), "resolved": n, "resolve_rate": round(n / max(1, len(res)), 4)}
json.dump({"summary": summ, "results": res}, open(f"{out}/eval_results.json", "w"), indent=2)
print("SCREEN_DONE", summ)
EOF
$PY experiments/SWE_bench_pro/check_history.py "$OUT" | head -5
