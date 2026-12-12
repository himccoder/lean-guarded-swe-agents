#!/bin/bash
# see spec.json R35
cd /app || exit 2
exec python /guard/probes/dsl_probe.py R35
