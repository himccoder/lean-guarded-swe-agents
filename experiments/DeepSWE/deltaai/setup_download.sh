#!/bin/bash -l
# DeltaAI one-time setup, run on a LOGIN node (no GPU, no allocation charge):
#   1. pull the vLLM ARM container as an Apptainer image
#   2. download Qwen3.8-27B and LAR-27B into a shared HF cache
# Everything goes to /work/hdd/YOUR_PROJECT/$USER: /projects/YOUR_PROJECT is nearly full and shared, and $HOME is 100 GB.
#
# Usage (on DeltaAI): nohup bash setup_download.sh > /work/hdd/YOUR_PROJECT/$USER/logs/setup_download.log 2>&1 &
set -uo pipefail

BASE=/work/hdd/YOUR_PROJECT/$USER
VLLM_TAG=${VLLM_TAG:-v0.34.0-aarch64}
MODELS=${MODELS-"Qwen/Qwen3.8-27B amazon/LAR-27B"}   # MODELS="" skips the model downloads
mkdir -p $BASE/{hf,containers,logs,venvs,apptainer_cache}
export HF_HOME=$BASE/hf
# Layer cache on /work (persistent). Unpacking goes to the login node's local NVMe /tmp:
# unpacking ~100k small files onto Lustre HDD crawled (>75 min, 2026-12-02).
export APPTAINER_CACHEDIR=$BASE/apptainer_cache APPTAINER_TMPDIR=${APPTAINER_TMPDIR:-/tmp/$USER-apptainer}
mkdir -p $APPTAINER_TMPDIR

echo "[$(date)] host=$(hostname) base=$BASE"

# 1. Container (in the background; CPU-heavy squashfs build, so niced)
SIF=$BASE/containers/vllm-openai-$VLLM_TAG.sif
if [ ! -s "$SIF" ]; then
  ( nice -n 10 apptainer pull "$SIF" docker://vllm/vllm-openai:$VLLM_TAG > $BASE/logs/apptainer_pull.log 2>&1 \
      && echo "[$(date)] CONTAINER_DONE $SIF" || echo "[$(date)] CONTAINER_FAILED (see logs/apptainer_pull.log)"
    rm -rf "$APPTAINER_TMPDIR" ) &
  PULL_PID=$!
else
  echo "container already present: $SIF"; PULL_PID=""
fi

# 2. Models, using a small venv with the HF CLI
module load python/3.11.9
if [ ! -x $BASE/venvs/hf/bin/hf ]; then
  python3 -m venv $BASE/venvs/hf && $BASE/venvs/hf/bin/pip install -q -U pip "huggingface_hub[hf_xet]"
fi
for M in $MODELS; do
  echo "[$(date)] downloading $M"
  for attempt in 1 2 3; do
    if $BASE/venvs/hf/bin/hf download "$M" > $BASE/logs/hf_download_$(echo $M | tr / _).log 2>&1; then
      echo "[$(date)] MODEL_DONE $M ($(du -shL $HF_HOME/hub/models--$(echo $M | sed 's#/#--#')/snapshots | cut -f1))"; break
    fi
    echo "[$(date)] download attempt $attempt failed for $M; retrying"; sleep 30
  done
done

[ -n "$PULL_PID" ] && wait $PULL_PID
echo "[$(date)] SETUP_DONE"
ls -la $BASE/containers; du -sh $HF_HOME/hub/* 2>/dev/null
