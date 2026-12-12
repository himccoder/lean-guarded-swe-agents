#!/bin/bash
# Serve one or more models in turn with vLLM on ONE GH200 GPU, for a DeepSWE run driven from the laptop
# (experiments/DeepSWE/deltaai/orchestrate.sh).
#
# main_job.sbatch runs this file from $BASE/scripts when the job STARTS, not when it is submitted.
# So a fix uploaded while the job is still queued takes effect without resubmitting (resubmitting loses queue age).
# Replace this file atomically (upload to a temp name, then mv) and never while a job is running it.
#
# For each model in MODELS, in order:
#   1. Start vLLM and wait for /health (STARTUP_TIMEOUT). If it fails: state startup_failed, go to the next model.
#   2. Run test_endpoint.py against the server. If it doesn't print PASS: state selftest_failed, go to the next model.
#   3. state ready. Serve until the laptop creates <job>.done-<name>, then go to the next model.
#      - If the laptop's heartbeat is older than HEARTBEAT_TIMEOUT: state abandoned and the job ends.
#        The heartbeat clock starts at "ready", so model loading never counts against it.
#        This is what stops a job that starts while the laptop is off from burning its whole time limit.
#      - If vLLM dies: state server_died. It is restarted up to SERVER_RESTARTS times, then the job goes to the next model.
# After the last model the state is finished and the job ends, which releases the GPU.
#
# Files in $BASE/serve/ (the laptop reads and writes them over ssh):
#   <job>.state            one line, replaced atomically: "<state> <name> <node> <port> <epoch>"
#   <job>.heartbeat        touched by the laptop every couple of minutes while the job runs
#   <job>.done-<name>      created by the laptop when it has finished with <name>
#   <job>.selftest-<name>  self-test output
#
# Env (all optional):
#   MODELS="Qwen/Qwen3.8-27B=Qwen3.8-27B amazon/LAR-27B=LAR-27B"   (repo=served-name pairs, in order)
#   HEARTBEAT_TIMEOUT=7200  STARTUP_TIMEOUT=2700  MAXLEN=262144  GPU_UTIL=0.90  MAX_SEQS=16  SELFTEST_LONGCTX=131072
#   VLLM_EXTRA_ARGS (appended to vllm serve)  SIF  BASE  SERVER_RESTARTS=1
#   ONLY_MODELS=Name1:Name2   serve only these served names from MODELS (orchestrate.sh sets it when it resubmits
#                             the job for the models that are not finished yet)
set -uo pipefail
BASE=${BASE:-/work/hdd/YOUR_PROJECT/$USER}
SERVE=$BASE/serve
SCRIPTS=${SCRIPTS:-$BASE/scripts}
MODELS=${MODELS:-"Qwen/Qwen3.8-27B=Qwen3.8-27B amazon/LAR-27B=LAR-27B"}
MAXLEN=${MAXLEN:-262144}
GPU_UTIL=${GPU_UTIL:-0.90}
MAX_SEQS=${MAX_SEQS:-16}   # vLLM's default (1024) exceeds the hybrid model's Mamba cache blocks (607 on a GH200) and fails startup
SIF=${SIF:-$BASE/containers/vllm-openai-v0.34.0-aarch64.sif}
SELFTEST_LONGCTX=${SELFTEST_LONGCTX:-131072}
STARTUP_TIMEOUT=${STARTUP_TIMEOUT:-2700}
HEARTBEAT_TIMEOUT=${HEARTBEAT_TIMEOUT:-7200}   # 2 h: a resubmitted job waits days in the queue, so wait out a closed lid
POLL=${POLL:-30}
SERVER_RESTARTS=${SERVER_RESTARTS:-1}
ONLY_MODELS=${ONLY_MODELS:-}
JOB=$SLURM_JOB_ID
PORT=$(( 20000 + JOB % 20000 ))
NODE=$(hostname -s)

export HF_HOME=$BASE/hf HF_HUB_OFFLINE=1
export XDG_CACHE_HOME=$BASE/cache VLLM_CACHE_ROOT=$BASE/cache/vllm TRITON_CACHE_DIR=$BASE/cache/triton
mkdir -p "$SERVE" "$BASE/cache"
[ -s ~/.vllm_key ] || { umask 077; openssl rand -hex 24 > ~/.vllm_key; }

mtime() { stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || echo 0; }
state() {
  echo "$1 ${2:--} $NODE $PORT $(date +%s)" > "$SERVE/$JOB.state.tmp" && mv -f "$SERVE/$JOB.state.tmp" "$SERVE/$JOB.state"
  echo "STATE: $1 ${2:-} ($(date))"
}
SERVER=""
stop_server() {
  if [ -n "$SERVER" ]; then kill "$SERVER" 2>/dev/null; wait "$SERVER" 2>/dev/null; SERVER=""; fi
}
CUR=""
trap 'echo "SIGNAL: job is being stopped (time limit or scancel)"; stop_server; state stopped "$CUR"; exit 0' TERM INT

echo "JOB=$JOB NODE=$NODE PORT=$PORT MODELS=[$MODELS] ONLY_MODELS=[$ONLY_MODELS] MAXLEN=$MAXLEN MAX_SEQS=$MAX_SEQS HEARTBEAT_TIMEOUT=$HEARTBEAT_TIMEOUT"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv

for pair in $MODELS; do
  MODEL=${pair%%=*}; NAME=${pair#*=}; CUR=$NAME
  if [ -n "$ONLY_MODELS" ] && [[ ":$ONLY_MODELS:" != *":$NAME:"* ]]; then echo "SKIP: $NAME not in ONLY_MODELS"; continue; fi
  if [ -e "$SERVE/$JOB.done-$NAME" ]; then echo "SKIP: $NAME already marked done"; continue; fi
  restarts=0
  while true; do   # one pass per server start; repeats only when vLLM dies while serving
    state loading "$NAME"
    echo "$NODE $PORT $NAME" > "$SERVE/$JOB.endpoint"
    apptainer exec --nv --bind /work/hdd/YOUR_PROJECT --bind "/u/$USER" \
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

    T0=$(date +%s); ok=1
    until curl -sf -o /dev/null "http://127.0.0.1:$PORT/health"; do
      if ! kill -0 "$SERVER" 2>/dev/null; then wait "$SERVER"; echo "STARTUP: $NAME server exited (code $?)"; ok=0; break; fi
      if [ $(( $(date +%s) - T0 )) -gt "$STARTUP_TIMEOUT" ]; then echo "STARTUP: $NAME not healthy after $STARTUP_TIMEOUT s"; ok=0; break; fi
      sleep 10
    done
    if [ $ok = 0 ]; then stop_server; state startup_failed "$NAME"; break; fi
    echo "STARTUP: $NAME healthy after $(( $(date +%s) - T0 )) s"

    echo "SELFTEST: $NAME begin $(date)"
    apptainer exec --bind /work/hdd/YOUR_PROJECT --bind "/u/$USER" "$SIF" \
      python3 "$SCRIPTS/test_endpoint.py" --url "http://127.0.0.1:$PORT" --name "$NAME" --long-context "$SELFTEST_LONGCTX" \
      2>&1 | tee "$SERVE/$JOB.selftest-$NAME"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv
    if ! grep -q '^PASS' "$SERVE/$JOB.selftest-$NAME"; then stop_server; state selftest_failed "$NAME"; break; fi

    state ready "$NAME"
    READY_AT=$(date +%s); died=0
    while true; do
      sleep "$POLL"
      if [ -e "$SERVE/$JOB.done-$NAME" ]; then echo "DONE: laptop finished with $NAME"; stop_server; state switching "$NAME"; break; fi
      if ! kill -0 "$SERVER" 2>/dev/null; then wait "$SERVER"; echo "SERVER: $NAME exited (code $?)"; SERVER=""; state server_died "$NAME"; died=1; break; fi
      hb=$(mtime "$SERVE/$JOB.heartbeat"); [ "$hb" -lt "$READY_AT" ] && hb=$READY_AT
      if [ $(( $(date +%s) - hb )) -gt "$HEARTBEAT_TIMEOUT" ]; then
        echo "HEARTBEAT: none from the laptop for over $HEARTBEAT_TIMEOUT s; ending the job to stop billing"
        stop_server; state abandoned "$NAME"; exit 0
      fi
    done
    if [ "$died" = 1 ] && [ "$restarts" -lt "$SERVER_RESTARTS" ]; then
      restarts=$((restarts + 1)); echo "RESTART: $NAME (restart $restarts of $SERVER_RESTARTS)"; continue
    fi
    break
  done
done
CUR=""
state finished
exit 0
