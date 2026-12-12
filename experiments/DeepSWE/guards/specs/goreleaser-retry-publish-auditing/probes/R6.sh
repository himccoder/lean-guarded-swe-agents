#!/bin/bash
cd /app
source /guard/probes/lib.sh
rc=0
guard_run internal/pipe/upload upload http 'TestGuard_Audit$' || rc=$?; [ $rc -ne 0 ] && exit $rc
guard_run internal/pipe/artifactory artifactory http 'TestGuard_Audit$' || rc=$?; exit $rc
