#!/bin/bash
# see spec.json R19
cd /app || exit 2
exec python /guard/probes/transports.py R19
