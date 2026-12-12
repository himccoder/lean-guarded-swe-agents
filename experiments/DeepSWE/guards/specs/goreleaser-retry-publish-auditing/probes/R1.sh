#!/bin/bash
cd /app
source /guard/probes/lib.sh
guard_run internal/pipe/upload upload http TestGuard_Status; exit $?
