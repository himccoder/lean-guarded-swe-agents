#!/bin/bash
# see spec.json R18
cd /app || exit 2
exec python /guard/probes/transports.py R18
