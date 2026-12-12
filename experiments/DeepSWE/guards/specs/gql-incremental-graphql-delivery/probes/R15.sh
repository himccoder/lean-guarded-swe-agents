#!/bin/bash
# see spec.json R15
cd /app || exit 2
exec python /guard/probes/scen.py R15
