#!/bin/bash
# Probe for requirement R27 (see spec.json). Logic lives in R27.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R27.py"
