#!/bin/bash
cd /app
source /guard/probes/lib.sh
guard_run internal/pipe/artifactory artifactory http TestGuard_Status; exit $?
