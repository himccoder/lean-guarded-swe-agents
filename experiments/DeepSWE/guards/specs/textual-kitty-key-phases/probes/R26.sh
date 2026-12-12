#!/bin/bash
# Probe for requirement R26 (see spec.json). Logic lives in R26.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R26.py"
