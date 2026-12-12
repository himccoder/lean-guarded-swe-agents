#!/bin/bash
# see spec.json R13
cd /app || exit 2
exec python /guard/probes/scen.py R13
