#!/bin/bash
# see spec.json R6
cd /app || exit 2
exec python /guard/probes/scen.py R6
