#!/bin/bash
# see spec.json R8
cd /app || exit 2
exec python /guard/probes/scen.py R8
