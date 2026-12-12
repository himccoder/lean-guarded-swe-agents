#!/bin/bash
# see spec.json R1
cd /app || exit 2
exec python /guard/probes/scen.py R1
