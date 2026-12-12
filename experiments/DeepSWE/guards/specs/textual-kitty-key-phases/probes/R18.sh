#!/bin/bash
# Probe for requirement R18 (see spec.json). Logic lives in R18.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R18.py"
