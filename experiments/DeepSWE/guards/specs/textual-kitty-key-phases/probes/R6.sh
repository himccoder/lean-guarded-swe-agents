#!/bin/bash
# Probe for requirement R6 (see spec.json). Logic lives in R6.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R6.py"
