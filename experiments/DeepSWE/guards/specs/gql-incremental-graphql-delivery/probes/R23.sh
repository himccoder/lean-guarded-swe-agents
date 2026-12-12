#!/bin/bash
# see spec.json R23
cd /app || exit 2
exec python /guard/probes/preserve.py R23
