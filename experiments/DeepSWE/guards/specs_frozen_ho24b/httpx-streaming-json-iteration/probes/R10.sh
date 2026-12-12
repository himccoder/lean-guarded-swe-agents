#!/bin/bash
cd /app
exec python -I -c "import sys; sys.path.insert(0, \"/guard/probes\"); exec(open(\"/guard/probes/R10.py\").read())"
