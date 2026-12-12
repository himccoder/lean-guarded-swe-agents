#!/bin/bash
# see spec.json R11
cd /app || exit 2
exec python /guard/probes/scen.py R11
