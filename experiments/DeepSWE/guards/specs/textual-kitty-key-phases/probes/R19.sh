#!/bin/bash
# Probe for requirement R19 (see spec.json). Logic lives in R19.py; shared helpers in klib.py.
cd /app || exit 2
exec python "$(dirname "$0")/R19.py"
