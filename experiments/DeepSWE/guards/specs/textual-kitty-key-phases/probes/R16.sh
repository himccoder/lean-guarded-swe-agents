#!/bin/bash
# Probe for requirement R16 (see spec.json). Logic lives in R16.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R16.py"
