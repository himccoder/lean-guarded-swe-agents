#!/bin/bash
# Probe for requirement R15 (see spec.json). Logic lives in R15.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R15.py"
