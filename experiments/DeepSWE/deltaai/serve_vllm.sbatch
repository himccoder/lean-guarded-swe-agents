#!/bin/bash
# Serve a Qwen3.8-family model (Qwen3.8-27B or LAR-27B) with vLLM on ONE GH200 GPU.
# Batch partition only: srun/interactive costs extra credits (Ricky's rule).
#
# Submit (on a DeltaAI login node):
#   sbatch --time=01:00:00 --export=ALL,SELFTEST_ONLY=1 serve_vllm.sbatch            # Qwen3.8-27B, unattended 1 h test
#   sbatch --time=24:00:00 --export=ALL,MODEL=amazon/LAR-27B,NAME=LAR-27B serve_vllm.sbatch
# The job writes NODE/PORT to its log and to $BASE/serve/<jobid>.endpoint.
# Once the server is healthy it runs test_endpoint.py against itself (tool call, reasoning split, decode speed,
# long-context prefill/decode) and logs the result, so a job that starts while nobody is watching still
# reports something. SELFTEST=0 skips that; SELFTEST_ONLY=1 stops the server (and the billing) right after it.
# Laptop tunnel (macOS can't bind :80 unprivileged, so use local port 28000; pier_ext_vllm.py adds it to Squid's Safe_ports):
#   ssh -N -o ControlMaster=no -o 'ControlPath=~/.ssh/cm-%r@%h:%p' -L 28000:<NODE>:<PORT> YOUR_NCSA_USER@dtai-login.delta.ncsa.illinois.edu
#
#SBATCH --job-name=vllm-serve
#SBATCH --account=YOUR_ACCOUNT
#SBATCH --partition=ghx4
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gpus-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=100g
#SBATCH --time=01:00:00
#SBATCH --output=/work/hdd/YOUR_PROJECT/%u/logs/serve-%j.out

set -uo pipefail
BASE=/work/hdd/YOUR_PROJECT/$USER
MODEL=${MODEL:-Qwen/Qwen3.8-27B}
NAME=${NAME:-Qwen3.8-27B}
MAXLEN=${MAXLEN:-262144}
GPU_UTIL=${GPU_UTIL:-0.90}
MAX_SEQS=${MAX_SEQS:-16}   # vLLM's default (1024) exceeds the hybrid model's Mamba cache blocks (607 on a GH200) and fails startup
SIF=${SIF:-$BASE/containers/vllm-openai-v0.34.0-aarch64.sif}
SELFTEST=${SELFTEST:-1}
SELFTEST_ONLY=${SELFTEST_ONLY:-0}
SELFTEST_LONGCTX=${SELFTEST_LONGCTX:-131072}
STARTUP_TIMEOUT=${STARTUP_TIMEOUT:-2700}   # seconds to wait for /health before giving up
PORT=$(( 20000 + SLURM_JOB_ID % 20000 ))

export HF_HOME=$BASE/hf HF_HUB_OFFLINE=1
export XDG_CACHE_HOME=$BASE/cache VLLM_CACHE_ROOT=$BASE/cache/vllm TRITON_CACHE_DIR=$BASE/cache/triton
mkdir -p $BASE/serve $BASE/cache
[ -s ~/.vllm_key ] || { umask 077; openssl rand -hex 24 > ~/.vllm_key; }

NODE=$(hostname -s)
echo "NODE=$NODE PORT=$PORT MODEL=$MODEL NAME=$NAME MAXLEN=$MAXLEN JOB=$SLURM_JOB_ID"
echo "$NODE $PORT $NAME" > $BASE/serve/$SLURM_JOB_ID.endpoint
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv

apptainer exec --nv --bind /work/hdd/YOUR_PROJECT --bind /u/$USER \
  --env "HF_HOME=$HF_HOME" --env "HF_HUB_OFFLINE=$HF_HUB_OFFLINE" \
  --env "XDG_CACHE_HOME=$XDG_CACHE_HOME" --env "VLLM_CACHE_ROOT=$VLLM_CACHE_ROOT" \
  --env "TRITON_CACHE_DIR=$TRITON_CACHE_DIR" \
  "$SIF" \
  vllm serve "$MODEL" \
    --served-model-name "$NAME" \
    --api-key "$(cat ~/.vllm_key)" \
    --host 0.0.0.0 --port "$PORT" \
    --tensor-parallel-size 1 \
    --language-model-only \
    --enable-auto-tool-choice --tool-call-parser qwen3_coder \
    --reasoning-parser qwen3 \
    --max-model-len "$MAXLEN" \
    --gpu-memory-utilization "$GPU_UTIL" \
    --max-num-seqs "$MAX_SEQS" \
    --enable-prefix-caching \
    ${VLLM_EXTRA_ARGS:-} &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' TERM INT

# Wait for the server (/health needs no API key), then self-test.
T0=$(date +%s)
until curl -sf -o /dev/null "http://127.0.0.1:$PORT/health"; do
  if ! kill -0 $SERVER 2>/dev/null; then wait $SERVER; echo "STARTUP: server exited (code $?) before becoming healthy"; exit 1; fi
  if [ $(( $(date +%s) - T0 )) -gt "$STARTUP_TIMEOUT" ]; then echo "STARTUP: not healthy after $STARTUP_TIMEOUT s"; kill $SERVER; exit 1; fi
  sleep 10
done
echo "STARTUP: server healthy after $(( $(date +%s) - T0 )) s"

if [ "$SELFTEST" = 1 ]; then
  echo "SELFTEST: begin $(date)"
  apptainer exec --bind /work/hdd/YOUR_PROJECT --bind /u/$USER "$SIF" \
    python3 "$BASE/scripts/test_endpoint.py" --url "http://127.0.0.1:$PORT" --name "$NAME" --long-context "$SELFTEST_LONGCTX"
  echo "SELFTEST: end $(date)"
  nvidia-smi --query-gpu=memory.used,memory.total --format=csv
fi
if [ "$SELFTEST_ONLY" = 1 ]; then
  echo "SELFTEST_ONLY: stopping server"; kill $SERVER; wait $SERVER; exit 0
fi
wait $SERVER
# e.g. VLLM_EXTRA_ARGS='--speculative-config {"method":"mtp","num_speculative_tokens":3}'  (MTP drafter, from the vLLM Qwen3.8 recipe)
