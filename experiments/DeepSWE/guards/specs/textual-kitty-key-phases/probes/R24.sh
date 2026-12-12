#!/bin/bash
# Probe for requirement R24 (see spec.json). Logic lives in R24.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R24.py"
