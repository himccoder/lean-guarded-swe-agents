#!/bin/bash
cd /app
exec env PYTHONPATH=/guard/probes PYTHONDONTWRITEBYTECODE=1 python /guard/probes/R11.py
