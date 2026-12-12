#!/bin/bash
# Probe for requirement R21 (see spec.json). Logic lives in R21.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R21.py"
