#!/bin/bash
# Probe for requirement R17 (see spec.json). Logic lives in R17.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R17.py"
