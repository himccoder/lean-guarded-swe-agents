#!/bin/bash
# see spec.json R20
cd /app || exit 2
exec python /guard/probes/transports.py R20
