#!/bin/bash
# Probe for requirement R2 (see spec.json). Logic lives in R2.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R2.py"
