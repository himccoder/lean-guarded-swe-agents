#!/bin/bash
export PYTHONPATH=/guard/probes PYTHONDONTWRITEBYTECODE=1
exec python3 /guard/probes/R0.py
