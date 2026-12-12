#!/bin/bash
# Probe for requirement R1 (see spec.json). Logic lives in R1.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R1.py"
