#!/bin/bash
# Probe for requirement R11 (see spec.json). Logic lives in R11.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R11.py"
