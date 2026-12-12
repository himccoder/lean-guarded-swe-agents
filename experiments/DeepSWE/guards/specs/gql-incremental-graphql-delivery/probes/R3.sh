#!/bin/bash
# see spec.json R3
cd /app || exit 2
exec python /guard/probes/scen.py R3
