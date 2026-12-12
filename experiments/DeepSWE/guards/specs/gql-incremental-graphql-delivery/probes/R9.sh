#!/bin/bash
# see spec.json R9
cd /app || exit 2
exec python /guard/probes/scen.py R9
