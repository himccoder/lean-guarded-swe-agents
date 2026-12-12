#!/bin/bash
# Probe for requirement R10 (see spec.json). Logic lives in R10.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R10.py"
