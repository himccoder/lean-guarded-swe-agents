#!/bin/bash
# see spec.json R26
cd /app || exit 2
exec python /guard/probes/dsl_probe.py R26
