#!/bin/bash
# Grader self-test for a new subset, then (only if it is clean) a DeepSeek baseline run on it.
#   1. run_selftest.sh: oracle must resolve every task, nop must resolve none, all graded.
#   2. Gate. If it fails, stop and list the bad tasks (replace them in the subset, then rerun this script).
#   3. run_agent.sh with the same settings as dev24_dsflash_r1 (deepseek-flash, effort max, 300 s call timeout,
#      no compaction, concurrency 2), with watchdog.sh logging the balance and the power source.
#
# Usage: experiments/DeepSWE/run_subset_chain.sh <subset.txt> <tag> [job_name]
#   e.g. nohup caffeinate -is experiments/DeepSWE/run_subset_chain.sh experiments/DeepSWE/subsets/ho24.txt ho24 \
#          >> tmp/runs/deepswe/ho24_chain.log 2>&1 &
# Rerunning resumes: a finished self-test is not redone, and run_agent.sh resumes the agent job.
set -uo pipefail
cd "$(dirname "$0")/../.."

SUBSET=$1; TAG=$2; JOB=${3:-${TAG}_dsflash_r1}
PY=.venv-pier/bin/python
OUT=tmp/runs/deepswe
log() { echo "[$(date '+%F %T')] $*"; }
notify() { osascript -e "display notification \"$1\" with title \"DeepSWE $TAG\" sound name \"Glass\"" >/dev/null 2>&1 || true; }

N=$(grep -c . "$SUBSET")
gate() {  # prints the problems; returns 0 when oracle = N/N resolved and nop = 0/N resolved, all graded
  $PY -I - "$OUT/selftest_${TAG}_oracle" "$OUT/selftest_${TAG}_nop" "$SUBSET" <<'EOF'
import json, subprocess, sys, tempfile, pathlib
oracle, nop, subset = sys.argv[1:4]
want = {l.strip() for l in open(subset) if l.strip()}
bad = []
for job, expect in ((oracle, 1), (nop, 0)):
    if not pathlib.Path(job).is_dir():
        print(f"missing {job}"); sys.exit(1)
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        subprocess.run([sys.executable, "-I", "experiments/DeepSWE/summarize.py", job, "--json", f.name],
                       check=True, stdout=subprocess.DEVNULL)
        rows = json.load(open(f.name))
    seen = {r["task"]: r for r in rows}
    for t in sorted(want):
        r = seen.get(t)
        if r is None or r["reward"] is None or r["reward"] != expect:
            bad.append(f"{pathlib.Path(job).name}: {t} reward={None if r is None else r['reward']} "
                       f"exception={None if r is None else r['exception']}")
print("\n".join(bad) if bad else "self-test gate PASS")
sys.exit(1 if bad else 0)
EOF
}

log "=== chain for $SUBSET ($N tasks), tag $TAG, agent job $JOB"
if out=$(gate 2>&1); then
  log "self-test already done and clean; skipping it"
else
  experiments/DeepSWE/run_selftest.sh "$SUBSET" "$TAG" 2
  if ! out=$(gate 2>&1); then
    log "SELF-TEST GATE FAILED; not starting the agent run:"; echo "$out"
    notify "Self-test gate failed for $TAG. See the chain log."; exit 1
  fi
fi
log "$out"
notify "Self-test clean for $TAG. Starting the DeepSeek run."

nohup experiments/DeepSWE/watchdog.sh "$JOB" 1 >/dev/null 2>&1 &
experiments/DeepSWE/run_agent.sh "$SUBSET" "$JOB" deepseek/deepseek-flash 2
rc=$?
log "run_agent.sh exit=$rc"
notify "DeepSeek run $JOB finished (exit $rc)."
log "CHAIN_DONE"
