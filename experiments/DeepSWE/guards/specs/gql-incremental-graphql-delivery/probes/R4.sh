#!/bin/bash
# see spec.json R4
cd /app || exit 2
exec python /guard/probes/scen.py R4
