#!/bin/bash
# Probe R10: see spec.json. Logic lives in R10.py (helpers in lib.py).
D=$(cd "$(dirname "$0")" && pwd)
cd /app 2>/dev/null || { echo "probe could not evaluate: /app missing"; exit 2; }
python "$D/R10.py"
rc=$?
case $rc in 0|1|2) exit $rc ;; *) echo "probe could not evaluate (python exit $rc)"; exit 2 ;; esac
