#!/bin/bash
# Copy a task's starting repository (/app in its agent image) to tmp/guard_repos/<task>, for read-only browsing
# with ordinary file tools. node_modules and Rust target/ are left out (too big; they are still in the image,
# and run_in_task.py runs commands against the full image).
#
# Usage: experiments/DeepSWE/guards/tools/extract_repo.sh <task>     (prints the directory)
set -euo pipefail
cd "$(dirname "$0")/../../../.."
T=$1
D=tmp/guard_repos/$T
if [ -d "$D" ]; then echo "$D"; exit 0; fi
IMG=$(.venv-pier/bin/python -I -c "import tomllib,sys;print(tomllib.load(open(sys.argv[1],'rb'))['environment']['docker_image'])" \
      "data/deep-swe/tasks/$T/task.toml")
docker image inspect "$IMG" >/dev/null 2>&1 || docker pull -q --platform linux/amd64 "$IMG" >&2
mkdir -p "$D.partial"
docker run --rm --network none --platform linux/amd64 -v "$PWD/$D.partial:/out" "$IMG" \
  bash -c 'cd /app && tar --exclude=./node_modules --exclude="*/node_modules" --exclude=./target -cf - . | tar -xf - -C /out' >&2
mv "$D.partial" "$D"
echo "$D"
