#!/bin/bash
# Run mini-swe-agent (the DeepSWE leaderboard scaffold) on a DeepSWE subset with Pier.
#
# Usage: experiments/DeepSWE/run_agent.sh <subset.txt> <job_name> <model> [concurrency] [-- extra pier args]
#   DeepSeek API reference run:
#     experiments/DeepSWE/run_agent.sh experiments/DeepSWE/subsets/dev24.txt dev24_dsflash_r1 deepseek/deepseek-flash 2
#   Self-hosted vLLM model (later, through the SSH tunnel; see DELTAAI_GUIDE.md):
#     OPENAI_BASE_URL=http://host.docker.internal:8000/v1 OPENAI_API_KEY=<vllm key> \
#       experiments/DeepSWE/run_agent.sh ... openai/<served-model-name> 2
#
# Settings (env vars): MSWEA_VERSION (default 2.4.6), MODEL_TIMEOUT (default 300 s), MAX_TOKENS (per-call output cap,
# default unset), REASONING_EFFORT (default max for
# deepseek/*, unset otherwise), MIN_BALANCE_USD (default 3, DeepSeek only),
# COMPACTION (default 0; 1 = context compaction, see pier_ext_compaction.py / mswea_compaction.py),
# GUARD_MODE (unset = no gate; control = generic refusal; guard = spec probes + Lean decision, see mswea_guard.py),
# GUARD_POLICY (guard mode: explicit_only | default | strict, see guards/lean/GuardPolicy.lean), GUARD_MAX_REJECTIONS (default 1),
# COMPACTION_JSON (compaction settings, default {"compaction_context_window": 262144}: the same window for every
# model, so all runs compact at the same point).
# The API key is read from the repo .env via --env-file.
set -uo pipefail
cd "$(dirname "$0")/../.."

SUBSET=$1; JOB=$2; MODEL=$3; CONC=${4:-2}
shift $(( $# < 4 ? $# : 4 )); [ "${1:-}" = "--" ] && shift
EXTRA=("$@")
PIER=.venv-pier/bin/pier
PY=.venv-pier/bin/python
OUT=tmp/runs/deepswe
MSWEA_VERSION=${MSWEA_VERSION:-2.4.6}

# Per-call LLM timeout (s). Without it a hung API call waits until the server drops it
# (~17 min seen on 2026-12-01 with DeepSeek), eating the 3 h wall-clock task budget.
# mini-swe-agent retries a failed call up to 10 times (MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT).
MODEL_TIMEOUT=${MODEL_TIMEOUT:-300}
# MAX_TOKENS (unset = the server's default): cap on the output of one model call. run_agent_selfhosted.sh sets it,
# so a thinking loop on our own server ends after MAX_TOKENS instead of running into MODEL_TIMEOUT and the retries.
MK="\"timeout\": $MODEL_TIMEOUT"; [ -n "${MAX_TOKENS:-}" ] && MK="$MK, \"max_tokens\": $MAX_TOKENS"
AK=(--ak "version=$MSWEA_VERSION" --ak "model_kwargs={$MK}")
case "$MODEL" in
  deepseek/*)
    AK+=(--ak "reasoning_effort=${REASONING_EFFORT:-max}")
    KEY=$(sed -nE 's/^[[:space:]]*(export[[:space:]]+)?DEEPSEEK_API_KEY[[:space:]]*=[[:space:]]*"?([^"[:space:]]+)"?.*/\2/p' .env | head -1)
    BAL=$(curl -s --max-time 20 https://api.deepseek.com/user/balance -H "Authorization: Bearer $KEY" \
          | $PY -I -c 'import sys,json;d=json.load(sys.stdin);print(next((b["total_balance"] for b in d["balance_infos"] if b["currency"]=="USD"),"0"))' 2>/dev/null || echo 0)
    echo "[$(date)] DeepSeek balance: \$$BAL"
    if $PY -I -c "import sys; sys.exit(0 if float('$BAL') >= float('${MIN_BALANCE_USD:-3}') else 1)"; then :; else
      echo "Balance \$$BAL is below \$${MIN_BALANCE_USD:-3}; top up first."; exit 2
    fi ;;
  *)
    [ -n "${REASONING_EFFORT:-}" ] && AK+=(--ak "reasoning_effort=$REASONING_EFFORT") ;;
esac

# Context compaction (Ricky, 2026-12-04: compact instead of failing near the context limit).
if [ "${COMPACTION:-0}" = 1 ]; then
  DEFAULT_COMPACTION='{"compaction_context_window": 262144}'
  AGENT=(--agent-import-path pier_ext_compaction:CompactingMiniSweAgent --ak "compaction=${COMPACTION_JSON:-$DEFAULT_COMPACTION}")
  export PYTHONPATH="$PWD/experiments/DeepSWE${PYTHONPATH:+:$PYTHONPATH}"
  echo "[$(date)] context compaction ON: ${COMPACTION_JSON:-$DEFAULT_COMPACTION}"
else
  AGENT=(--agent mini-swe-agent)
fi

# Submission gate (guarding experiment, EXPERIMENT_LOG §13): GUARD_MODE=control refuses the first
# GUARD_MAX_REJECTIONS (default 1) submissions with a generic "re-check every requirement" message.
# See mswea_guard.py / pier_ext_guard.py. Not combinable with COMPACTION (both replace the agent class).
if [ -n "${GUARD_MODE:-}" ]; then
  if [ "${COMPACTION:-0}" = 1 ]; then echo "GUARD_MODE and COMPACTION=1 can't be combined yet"; exit 2; fi
  AGENT=(--agent-import-path pier_ext_guard:GuardedMiniSweAgent --ak "guard_mode=$GUARD_MODE"
         --ak "guard_max_rejections=${GUARD_MAX_REJECTIONS:-1}" --ak "guard_policy=${GUARD_POLICY:-default}")
  export PYTHONPATH="$PWD/experiments/DeepSWE${PYTHONPATH:+:$PYTHONPATH}"
  echo "[$(date)] submission gate ON: mode $GUARD_MODE, max rejections ${GUARD_MAX_REJECTIONS:-1}, policy ${GUARD_POLICY:-default}"
fi

INCLUDES=()
while read -r t; do [ -n "$t" ] && INCLUDES+=(-i "$t"); done < "$SUBSET"
echo "[$(date)] $MODEL on $(( ${#INCLUDES[@]} / 2 )) tasks -> $OUT/$JOB (concurrency $CONC, mini-swe-agent $MSWEA_VERSION)"

# Rerunning with the same job name and identical settings resumes the job (finished
# trials are kept). `pier jobs resume -p <job_dir>` also works and drops CancelledError trials.
$PIER run -p data/deep-swe/tasks "${INCLUDES[@]}" "${AGENT[@]}" --model "$MODEL" \
  "${AK[@]}" -n "$CONC" -y -q --env-file .env -o "$OUT" --job-name "$JOB" ${EXTRA[@]+"${EXTRA[@]}"}
echo "[$(date)] pier exit=$?"
$PY -I experiments/DeepSWE/summarize.py "$OUT/$JOB" --subset "$SUBSET"
echo "[$(date)] AGENT_RUN_DONE"
