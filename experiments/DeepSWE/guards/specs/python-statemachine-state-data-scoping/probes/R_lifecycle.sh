#!/bin/bash
cd /app && PYTHONPATH=/guard/probes exec python -W ignore -c "import h; h.run(\"/guard/probes/R_lifecycle.py\")"
