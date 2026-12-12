#!/bin/bash
# see spec.json R17
cd /app || exit 2
exec python /guard/probes/scen.py R17
