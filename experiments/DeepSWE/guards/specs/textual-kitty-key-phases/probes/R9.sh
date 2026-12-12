#!/bin/bash
# Probe for requirement R9 (see spec.json). Logic lives in R9.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R9.py"
