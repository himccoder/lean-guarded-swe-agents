#!/bin/bash
# see spec.json R21
cd /app || exit 2
exec python /guard/probes/transports.py R21
