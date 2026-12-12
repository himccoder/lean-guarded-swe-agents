#!/bin/bash
# Probe for requirement R4 (see spec.json). Logic lives in R4.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R4.py"
