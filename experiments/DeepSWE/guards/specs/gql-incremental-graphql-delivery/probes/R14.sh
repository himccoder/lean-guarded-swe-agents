#!/bin/bash
# see spec.json R14
cd /app || exit 2
exec python /guard/probes/scen.py R14
