#!/bin/bash
# Laptop side of a main DeepSWE run. It watches a DeltaAI serving job (main_job.sbatch -> serve_models.sh), drives
# the agent runs from this Mac, and recovers from the usual interruptions without anyone resubmitting by hand.
#
#   experiments/DeepSWE/deltaai/orchestrate.sh <jobid> [subset] [run_prefix]
#   e.g. nohup caffeinate -is experiments/DeepSWE/deltaai/orchestrate.sh 3738960 > tmp/runs/deepswe/orch-3738960.log 2>&1 &
#
# Every POLL seconds:
# - While the job is RUNNING it touches <job>.heartbeat. Without that, serve_models.sh ends the job after
#   HEARTBEAT_TIMEOUT (2 h), so a laptop that is gone costs at most ~2 GPU-hours. A shorter absence (lid closed
#   for a class) only pauses the run; logging in again resumes it on the same job.
# - When the job reports "ready <name>" and that model's run is not complete, it opens the tunnel and runs
#   run_agent_selfhosted.sh on the subset (context compaction on). When the run is complete it creates
#   <job>.done-<name>, so the job moves on to the next model.
# - "Complete" is decided by check_run.py, which also moves aside trials that must be redone: cancelled ones,
#   ungraded ones, and ones where mini-swe-agent died on an LLM/connection error. A rerun with the same run name
#   then redoes only those tasks (Pier keeps every other finished trial).
# - If a run ends with tasks still missing, it is resumed, up to MAX_ATTEMPTS natural ends per model.
#
# Recovery:
# - DeltaAI unreachable (SSH master gone, e.g. the lid was closed) for OFFLINE_POLLS polls: the agent run is stopped,
#   so tasks are cancelled and redone later instead of failing. Logging in again lets it carry on by itself.
# - Server not ready any more (vLLM died and is being restarted, job ending): the agent run is stopped; it resumes
#   when the model is served again. Stops like these are not counted as attempts.
# - Tunnel dead while the server is fine (new SSH master after a re-login): the tunnel is reopened.
# - Job ended early, i.e. abandoned (laptop gone), Slurm TIMEOUT, NODE_FAIL or PREEMPTED: it resubmits
#   main_job.sbatch from the login node with ONLY_MODELS=<unfinished models> and follows the new job,
#   up to MAX_RESUBMITS times. It never resubmits after scancel (CANCELLED) or after a job that went through all
#   its models (e.g. a model that fails to start would fail again).
# - Docker not running: it starts Docker Desktop.
#
# Needs: the SSH master open (log in with the ControlMaster command in EXPERIMENT_LOG), the Mac plugged in, awake
# and with the lid OPEN (closing the lid sleeps the Mac even under caffeinate). macOS notifications report a lost
# connection, the job starting, a model finishing, a resubmission and the end.
#
# Env: POLL (60), CONC (2), LPORT (28000), MAX_ATTEMPTS (3), MAX_RESUBMITS (3), OFFLINE_POLLS (2), MODELS (must
# match serve_models.sh), COMPACTION_JSON, MODEL_TIMEOUT, MAX_TOKENS, EXTRA_AK (one extra --ak value, e.g. a step
# cap for tests), NOTIFY (1).
# Testing only: REMOTE_MODE=local runs the "remote" commands with local bash, BASE is the remote work dir,
# TUNNEL=0 skips the tunnel, and while the file OFFLINE_FLAG exists the remote side counts as unreachable.
set -uo pipefail
set -m   # each background job gets its own process group, so an agent run can be stopped as a whole
cd "$(dirname "$0")/../../.."

JOB=${1:-}
SUBSET=${2:-experiments/DeepSWE/subsets/dev24.txt}
PREFIX=${3:-dev24}
POLL=${POLL:-60}
CONC=${CONC:-2}
LPORT=${LPORT:-28000}
HOST=YOUR_NCSA_USER@dtai-login.delta.ncsa.illinois.edu
BASE=${BASE:-/work/hdd/YOUR_PROJECT/YOUR_NCSA_USER}
SERVE=$BASE/serve
SCRIPTS=$BASE/scripts
MODELS=${MODELS:-"Qwen/Qwen3.8-27B=Qwen3.8-27B amazon/LAR-27B=LAR-27B"}
TUNNEL=${TUNNEL:-1}
MAX_ATTEMPTS=${MAX_ATTEMPTS:-3}
MAX_RESUBMITS=${MAX_RESUBMITS:-3}
OFFLINE_POLLS=${OFFLINE_POLLS:-2}
AKARGS=(); [ -n "${EXTRA_AK:-}" ] && AKARGS=(--ak "$EXTRA_AK")
OUT=tmp/runs/deepswe
SD=$OUT/orch-state/$PREFIX            # per-model attempt counts and give-up marks; survive an orchestrator restart
PY=.venv-pier/bin/python
ENVFILE=${VLLM_ENV_FILE:-vllm.env}
export COMPACTION=1
export COMPACTION_JSON=${COMPACTION_JSON:-'{"compaction_context_window": 262144, "compaction_summary_model_kwargs": {"chat_template_kwargs": {"enable_thinking": false}}}'}
export MODEL_TIMEOUT=${MODEL_TIMEOUT:-1800}
export MAX_TOKENS=${MAX_TOKENS:-32768}
SSHO=(-o BatchMode=yes -o ControlMaster=no -o 'ControlPath=~/.ssh/cm-%r@%h:%p' -o ConnectTimeout=30)

log() { echo "[$(date '+%F %T')] $*"; }
notify() {  # macOS banner + sound
  [ "${NOTIFY:-1}" = 1 ] || return 0
  osascript -e "display notification \"$1\" with title \"DeepSWE orchestrator\" sound name \"Glass\"" >/dev/null 2>&1 || true
}
R() {  # run a command on the DeltaAI login node
  if [ -n "${OFFLINE_FLAG:-}" ] && [ -e "$OFFLINE_FLAG" ]; then return 255; fi
  if [ "${REMOTE_MODE:-ssh}" = local ]; then bash -c "$1"; else ssh "${SSHO[@]}" "$HOST" "$1"; fi
}
TNODE=""; TPORT=""
tunnel() {  # tunnel open <node> <port> | tunnel close   (local LPORT -> node:port through the SSH master)
  [ "$TUNNEL" = 1 ] || return 0
  if [ -n "$TNODE" ]; then ssh "${SSHO[@]}" -O cancel -L "$LPORT:$TNODE:$TPORT" "$HOST" >/dev/null 2>&1; TNODE=""; TPORT=""; fi
  [ "$1" = open ] || return 0
  ssh "${SSHO[@]}" -O cancel -L "$LPORT:$2:$3" "$HOST" >/dev/null 2>&1   # a stale forward on this master, if any
  ssh "${SSHO[@]}" -O forward -L "$LPORT:$2:$3" "$HOST" >/dev/null 2>&1 || return 1
  TNODE=$2; TPORT=$3
}
server_ok() { [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$LPORT/health")" = 200 ]; }
ensure_docker() {
  docker info >/dev/null 2>&1 && return 0
  log "Docker is not running; starting Docker Desktop"; open -a Docker >/dev/null 2>&1
  local i; for i in $(seq 1 36); do sleep 5; docker info >/dev/null 2>&1 && { log "Docker is up"; return 0; }; done
  log "WARNING: Docker did not start"; notify "Docker did not start. Please open Docker Desktop."; return 1
}
check_model() {  # 0 if every task of the model's run has a usable graded trial; moves aside trials to redo
  local o rc
  o=$($PY -I experiments/DeepSWE/deltaai/check_run.py "$OUT/${PREFIX}_$1" "$SUBSET" --quarantine "$OUT/_quarantine" 2>&1); rc=$?
  echo "$o" | while IFS= read -r l; do [ -n "$l" ] && log "$l"; done
  return $rc
}
model_finished() { [ -e "$SD/$1.gaveup" ] || check_model "$1"; }
attempts() { cat "$SD/$1.attempts" 2>/dev/null || echo 0; }
cleanup_containers() {  # containers of this run's trials that a stopped Pier left behind
  local d p ps="" id proj n=0
  for d in "$OUT/${PREFIX}_$1"/*/; do
    [ -d "$d" ] && ps="$ps $(basename "$d" | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9_-]/-/g')"
  done
  [ -n "$ps" ] || return 0
  while read -r id proj; do
    for p in $ps; do case "$proj" in "$p"*) docker rm -f "$id" >/dev/null 2>&1 && n=$((n + 1)); break;; esac; done
  done < <(docker ps -a --format '{{.ID}} {{.Label "com.docker.compose.project"}}' 2>/dev/null)
  while read -r id; do
    for p in $ps; do case "$id" in "$p"*) docker network rm "$id" >/dev/null 2>&1; break;; esac; done
  done < <(docker network ls --format '{{.Name}}' 2>/dev/null)
  [ "$n" -gt 0 ] && log "removed $n leftover containers of $1"
  return 0
}

RUN_PID=""; RUN_NAME=""
start_run() {  # start_run <name> <node> <port>
  ensure_docker || return 1
  tunnel open "$2" "$3" || { log "WARNING: could not open the tunnel to $2:$3"; return 1; }
  local i; for i in $(seq 1 6); do server_ok && break; sleep 5; done
  server_ok || { log "WARNING: the server does not answer on 127.0.0.1:$LPORT"; return 1; }
  RUN_NAME=$1
  log "starting agent run ${PREFIX}_$1 (attempt $(( $(attempts "$1") + 1 )) of $MAX_ATTEMPTS) -> $OUT/orch-$ROOT-$1.log"
  experiments/DeepSWE/run_agent_selfhosted.sh "$SUBSET" "${PREFIX}_$1" "$1" "$LPORT" "$CONC" \
    ${AKARGS[@]+"${AKARGS[@]}"} >> "$OUT/orch-$ROOT-$1.log" 2>&1 &
  RUN_PID=$!
}
stop_run() {  # stop_run <reason>: in-flight trials become CancelledError and are redone on the next attempt
  [ -n "$RUN_PID" ] || return 0
  local i
  log "stopping agent run $RUN_NAME: $1"
  kill -TERM -- "-$RUN_PID" 2>/dev/null
  for i in $(seq 1 12); do pgrep -g "$RUN_PID" >/dev/null 2>&1 || break; sleep 5; done   # let Pier stop its containers
  kill -KILL -- "-$RUN_PID" 2>/dev/null
  wait "$RUN_PID" 2>/dev/null
  RUN_PID=""
  cleanup_containers "$RUN_NAME"
}
TOLD=" "
tell_done() {  # tell the job to move past <name>
  [[ "$TOLD" == *" $JOB:$1 "* ]] && return 0
  if R "touch $SERVE/$JOB.done-$1" >/dev/null 2>&1; then TOLD="$TOLD$JOB:$1 "; log "told job $JOB that $1 is done"; tunnel close; fi
}
final_summary() {
  local p n
  for p in $MODELS; do
    n=${p#*=}
    [ -d "$OUT/${PREFIX}_$n" ] || continue
    log "results ${PREFIX}_$n: $($PY -I experiments/DeepSWE/summarize.py "$OUT/${PREFIX}_$n" --subset "$SUBSET" 2>/dev/null | grep -E '^trials:' | tail -1)"
  done
}

[ -n "$JOB" ] || { echo "usage: $0 <jobid> [subset] [run_prefix]"; exit 2; }
[ -f "$SUBSET" ] || { echo "subset $SUBSET not found"; exit 2; }
mkdir -p "$SD" "$OUT/_quarantine"
ensure_docker || exit 2
if ! grep -qs '^VLLM_API_KEY=' "$ENVFILE"; then   # fetch the server key once, without printing it
  key=$(R '[ -s ~/.vllm_key ] || (umask 077; openssl rand -hex 24 > ~/.vllm_key); cat ~/.vllm_key') && [ -n "$key" ] \
    || { log "could not read ~/.vllm_key on DeltaAI"; exit 2; }
  (umask 077; echo "VLLM_API_KEY=$key" > "$ENVFILE"); unset key
  log "wrote $ENVFILE"
fi
export VLLM_ENV_FILE=$ENVFILE
ROOT=$JOB
log "watching job $JOB: subset $SUBSET ($(grep -c . "$SUBSET") tasks), runs $OUT/${PREFIX}_<model>, conc $CONC, poll ${POLL}s"
log "models: $MODELS; max_tokens $MAX_TOKENS; compaction $COMPACTION_JSON"
trap 'log "orchestrator interrupted"; stop_run "orchestrator interrupted"; tunnel close; exit 1' INT TERM

RESUBMITS=0; SUBMIT_FAILS=0; ENDCHECKS=0; FAILS=0; TFAILS=0; LAST=""; SEEN_RUNNING=0
while true; do
  out=$(R "squeue -h -j $JOB -o %T 2>/dev/null; echo '|'; cat $SERVE/$JOB.state 2>/dev/null; echo '|END'" 2>/dev/null)
  if [[ "$out" != *"|END"* ]]; then
    FAILS=$((FAILS + 1))
    if [ "$FAILS" = 1 ]; then
      log "WARNING: cannot reach DeltaAI (SSH master down?). Log in again in a Terminal; retrying every ${POLL}s."
      notify "Lost the DeltaAI connection. Log in again in Terminal (Duo) within 2 hours."
    fi
    [ "$FAILS" -ge "$OFFLINE_POLLS" ] && [ -n "$RUN_PID" ] && { stop_run "DeltaAI unreachable (resumes when it is back)"; tunnel close; }
    sleep "$POLL"; continue
  fi
  [ "$FAILS" -gt 0 ] && log "connection to DeltaAI restored after $FAILS failed polls"; FAILS=0
  slurm=$(echo "${out%%|*}" | tr -d '[:space:]')
  rest=${out#*|}; rest=${rest%|END*}
  st=""; name=""; node=""; port=""
  read -r st name node port _ <<< "$(echo $rest)"
  [ "$JOB $slurm $st $name" != "$LAST" ] && log "job $JOB: ${slurm:-gone}  server: ${st:-none} ${name:-}" && LAST="$JOB $slurm $st $name"

  # 1. The job has ended: finish, or resubmit it for the unfinished models.
  if [ -z "$slurm" ]; then
    stop_run "job $JOB ended"; tunnel close
    end=$(R "sacct -X -n -j $JOB -o State%30 2>/dev/null | head -1" 2>/dev/null | awk '{print $1}')
    if [ -z "$end" ] && [ "$ENDCHECKS" -lt 5 ]; then ENDCHECKS=$((ENDCHECKS + 1)); sleep "$POLL"; continue; fi
    ENDCHECKS=0
    log "job $JOB ended (Slurm: ${end:-unknown}; last server state: ${st:-none} ${name:-})"
    remaining=""
    for p in $MODELS; do n=${p#*=}; model_finished "$n" || remaining="$remaining${remaining:+:}$n"; done
    if [ -z "$remaining" ]; then
      log "all models finished"; final_summary; notify "DeepSWE run finished for all models."; break
    fi
    case "$st/$end" in abandoned/*|*/TIMEOUT|*/NODE_FAIL|*/PREEMPTED|*/BOOT_FAIL) why=early;; *) why="";; esac
    if [ -n "$why" ] && [ "$RESUBMITS" -lt "$MAX_RESUBMITS" ]; then
      new=$(R "cd $SCRIPTS && sbatch --parsable --export=ALL,ONLY_MODELS=$remaining main_job.sbatch" 2>&1 | tail -1 | tr -d '[:space:]')
      new=${new%%;*}
      if [[ "$new" =~ ^[0-9]+$ ]]; then
        RESUBMITS=$((RESUBMITS + 1)); SUBMIT_FAILS=0
        log "resubmitted as job $new for $remaining (resubmission $RESUBMITS of $MAX_RESUBMITS)"
        notify "Job $JOB ended early (${st:-?} ${end:-?}). Resubmitted as $new for $remaining."
        JOB=$new; LAST=""; SEEN_RUNNING=0; sleep "$POLL"; continue
      fi
      SUBMIT_FAILS=$((SUBMIT_FAILS + 1)); log "WARNING: resubmission failed: $new"
      [ "$SUBMIT_FAILS" -lt 5 ] && { sleep "$POLL"; continue; }
    fi
    log "not resubmitting (server '${st:-none}', Slurm '${end:-unknown}', resubmissions $RESUBMITS of $MAX_RESUBMITS). Unfinished: $remaining"
    final_summary; notify "Job $JOB ended; not resubmitted. Unfinished: $remaining. See the orchestrator log."
    break
  fi

  # 2. Heartbeat while the job runs.
  if [ "$slurm" = RUNNING ]; then
    R "touch $SERVE/$JOB.heartbeat" >/dev/null 2>&1 || log "WARNING: heartbeat failed"
    [ "$SEEN_RUNNING" = 1 ] || { notify "Job $JOB started on DeltaAI. Keep the Mac plugged in with the lid open."; SEEN_RUNNING=1; }
  fi

  # 3. The agent run in progress.
  if [ -n "$RUN_PID" ]; then
    if ! kill -0 "$RUN_PID" 2>/dev/null; then              # it ended by itself
      wait "$RUN_PID" 2>/dev/null; rc=$?; RUN_PID=""
      echo $(( $(attempts "$RUN_NAME") + 1 )) > "$SD/$RUN_NAME.attempts"
      log "agent run $RUN_NAME ended (exit $rc, attempt $(attempts "$RUN_NAME") of $MAX_ATTEMPTS)"
      cleanup_containers "$RUN_NAME"
      if check_model "$RUN_NAME"; then
        notify "$RUN_NAME finished all tasks."; tell_done "$RUN_NAME"
      elif [ "$(attempts "$RUN_NAME")" -ge "$MAX_ATTEMPTS" ]; then
        log "giving up on the missing tasks of $RUN_NAME after $MAX_ATTEMPTS attempts"
        touch "$SD/$RUN_NAME.gaveup"; notify "$RUN_NAME: some tasks still missing after $MAX_ATTEMPTS attempts; moving on."
        tell_done "$RUN_NAME"
      fi                                                   # otherwise step 4 resumes it now
    elif [ "$slurm" != RUNNING ] || [ "$st" != ready ] || [ "$name" != "$RUN_NAME" ]; then
      stop_run "server is now '${st:-none} ${name:-}' (resumes when it is served again)"; tunnel close
    elif ! server_ok; then
      TFAILS=$((TFAILS + 1))
      if [ "$TFAILS" -ge 2 ]; then
        log "the server does not answer through the tunnel; reopening it"; TFAILS=0
        tunnel open "$node" "$port" || log "WARNING: could not reopen the tunnel"
      fi
    else
      TFAILS=0
    fi
  fi

  # 4. A model is ready and its run is not complete: start or resume it.
  if [ -z "$RUN_PID" ] && [ "$slurm" = RUNNING ] && [ "$st" = ready ] && [ -n "$name" ]; then
    if model_finished "$name"; then
      tell_done "$name"
    else
      start_run "$name" "$node" "$port" || log "could not start the run for $name; retrying next poll"
    fi
  fi
  sleep "$POLL"
done
tunnel close
log "orchestrator done"
