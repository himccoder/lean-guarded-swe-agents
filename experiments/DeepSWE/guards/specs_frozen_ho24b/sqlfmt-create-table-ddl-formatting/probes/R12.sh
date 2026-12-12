#!/bin/bash
cd /app
exec env PYTHONPATH=/guard/probes PYTHONDONTWRITEBYTECODE=1 python /guard/probes/R12.py
