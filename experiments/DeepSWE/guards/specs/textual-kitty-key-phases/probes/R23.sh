#!/bin/bash
# Probe for requirement R23 (see spec.json). Logic lives in R23.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R23.py"
