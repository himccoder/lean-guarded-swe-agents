#!/bin/bash
# Probe for requirement R22 (see spec.json). Logic lives in R22.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R22.py"
