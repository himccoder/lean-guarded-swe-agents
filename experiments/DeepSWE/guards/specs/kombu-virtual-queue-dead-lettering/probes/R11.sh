#!/bin/bash
cd /app || exit 2
PYTHONPATH=/guard/probes exec python /guard/probes/r11.py
