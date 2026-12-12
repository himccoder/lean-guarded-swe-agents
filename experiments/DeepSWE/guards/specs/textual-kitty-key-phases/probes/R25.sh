#!/bin/bash
# Probe for requirement R25 (see spec.json). Logic lives in R25.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R25.py"
