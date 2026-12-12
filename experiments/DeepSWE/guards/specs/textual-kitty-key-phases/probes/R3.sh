#!/bin/bash
# Probe for requirement R3 (see spec.json). Logic lives in R3.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R3.py"
