#!/bin/bash
# see spec.json R25
cd /app || exit 2
exec python /guard/probes/preserve.py R25
