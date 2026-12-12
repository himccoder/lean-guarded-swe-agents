#!/bin/bash
# see spec.json R32
cd /app || exit 2
exec python /guard/probes/dsl_probe.py R32
