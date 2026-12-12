#!/bin/bash
# Probe for requirement R8 (see spec.json). Logic lives in R8.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R8.py"
