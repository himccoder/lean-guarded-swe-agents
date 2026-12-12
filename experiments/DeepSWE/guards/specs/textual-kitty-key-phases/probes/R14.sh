#!/bin/bash
# Probe for requirement R14 (see spec.json). Logic lives in R14.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R14.py"
