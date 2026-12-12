#!/bin/bash
# Run mini-swe-agent on DeepSWE against a self-hosted vLLM model (DeltaAI) reached
# through an SSH tunnel on this Mac. Wraps run_agent.sh. That script is not edited
# here, so a run already executing it is not disturbed.
#
# Prereqs:
#   1. serve_vllm.sbatch job running on DeltaAI; its NODE/PORT are in the job log.
#   2. Tunnel from this Mac (local port must NOT be 80/443; macOS needs root for <1024):
#        ssh -N -o ControlMaster=no -o 'ControlPath=~/.ssh/cm-%r@%h:%p' \
#            -L 28000:<NODE>:<PORT> YOUR_NCSA_USER@dtai-login.delta.ncsa.illinois.edu
#   3. vllm.env in the repo root (git-ignored) containing VLLM_API_KEY=<contents of ~/.vllm_key on DeltaAI>
#      (VLLM_ENV_FILE=<path> uses another file, e.g. the local llama.cpp test server's key)
#
# Usage: experiments/DeepSWE/run_agent_selfhosted.sh <subset.txt> <job_name> <served_model_name> [local_port] [concurrency] [extra pier args...]
#   e.g. experiments/DeepSWE/run_agent_selfhosted.sh experiments/DeepSWE/subsets/smoke1.txt smoke_qwen38_bandit Qwen3.8-27B 28000 1
#   Step cap for a plumbing test: append  --ak 'config_yaml="agent:\n  step_limit: 15\n"'
set -uo pipefail
cd "$(dirname "$0")/../.."

SUBSET=$1; JOB=$2; NAME=$3; LPORT=${4:-28000}; CONC=${5:-2}
shift $(( $# < 5 ? $# : 5 ))
ENVFILE=${VLLM_ENV_FILE:-vllm.env}
KEY=$(sed -nE 's/^[[:space:]]*VLLM_API_KEY[[:space:]]*=[[:space:]]*"?([^"[:space:]]+)"?.*/\1/p' "$ENVFILE" 2>/dev/null | head -1)
[ -n "$KEY" ] || { echo "$ENVFILE with VLLM_API_KEY=... not found"; exit 2; }

# Preflight: tunnel up and the served model name matches.
MODELS=$(curl -s --max-time 20 "http://127.0.0.1:$LPORT/v1/models" -H "Authorization: Bearer $KEY")
echo "$MODELS" | grep -q "\"$NAME\"" || { echo "Tunnel/server check failed on 127.0.0.1:$LPORT: $MODELS"; exit 2; }
echo "[$(date)] server on 127.0.0.1:$LPORT serves $NAME"

export OPENAI_BASE_URL="http://host.docker.internal:$LPORT/v1"   # how containers reach the Mac
export OPENAI_API_KEY="$KEY"
export PIER_EXTRA_PROXY_PORTS="$LPORT"                            # see pier_ext_vllm.py
export PYTHONPATH="$PWD/experiments/DeepSWE${PYTHONPATH:+:$PYTHONPATH}"
# Our own server: a long thinking turn can legitimately take many minutes on one GPU,
# so the per-call timeout guards only against a dead tunnel.
export MODEL_TIMEOUT=${MODEL_TIMEOUT:-1800}
# Output cap per call: Qwen's recommended output length. vLLM trims it when prompt + cap > max_model_len (no error).
# A capped turn without a tool call is a format error to mini-swe-agent, which then asks the model again.
export MAX_TOKENS=${MAX_TOKENS:-32768}

# model_class=litellm uses chat completions, the same mini-swe-agent model class as the
# DeepSeek runs. Pier's default for openai/* is the Responses API.
exec experiments/DeepSWE/run_agent.sh "$SUBSET" "$JOB" "openai/$NAME" "$CONC" -- \
  --environment-import-path pier_ext_vllm:VllmDockerEnvironment --ak model_class=litellm "$@"
