#!/bin/bash
# see spec.json R10
cd /app || exit 2
exec python /guard/probes/scen.py R10
