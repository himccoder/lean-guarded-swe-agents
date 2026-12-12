#!/bin/bash
# see spec.json R22
cd /app || exit 2
exec python /guard/probes/transports.py R22
