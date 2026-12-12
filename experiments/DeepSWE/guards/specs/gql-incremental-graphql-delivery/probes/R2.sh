#!/bin/bash
# see spec.json R2
cd /app || exit 2
exec python /guard/probes/scen.py R2
