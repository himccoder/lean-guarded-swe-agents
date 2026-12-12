#!/bin/bash
# Probe for requirement R7 (see spec.json). Logic lives in R7.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R7.py"
