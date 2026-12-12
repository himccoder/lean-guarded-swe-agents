#!/bin/bash
# see spec.json R5
cd /app || exit 2
exec python /guard/probes/scen.py R5
