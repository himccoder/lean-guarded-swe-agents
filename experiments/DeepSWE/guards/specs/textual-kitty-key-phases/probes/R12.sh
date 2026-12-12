#!/bin/bash
# Probe for requirement R12 (see spec.json). Logic lives in R12.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R12.py"
