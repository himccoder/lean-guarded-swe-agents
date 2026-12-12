#!/bin/bash
# see spec.json R24
cd /app || exit 2
exec python /guard/probes/preserve.py R24
