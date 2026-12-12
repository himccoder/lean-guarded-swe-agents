#!/bin/bash
# Probe for requirement R13 (see spec.json). Logic lives in R13.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R13.py"
