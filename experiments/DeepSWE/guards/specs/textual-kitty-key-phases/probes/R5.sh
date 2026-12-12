#!/bin/bash
# Probe for requirement R5 (see spec.json). Logic lives in R5.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R5.py"
