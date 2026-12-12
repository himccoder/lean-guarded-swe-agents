#!/bin/bash
# Probe for requirement R20 (see spec.json). Logic lives in R20.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R20.py"
