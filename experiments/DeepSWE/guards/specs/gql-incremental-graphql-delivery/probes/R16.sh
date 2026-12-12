#!/bin/bash
# see spec.json R16
cd /app || exit 2
exec python /guard/probes/scen.py R16
