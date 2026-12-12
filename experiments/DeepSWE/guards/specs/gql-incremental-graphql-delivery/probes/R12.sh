#!/bin/bash
# see spec.json R12
cd /app || exit 2
exec python /guard/probes/scen.py R12
