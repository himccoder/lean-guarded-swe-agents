#!/bin/bash
cd /app
source /guard/probes/lib.sh
rc=0
guard_run internal/pipe/upload upload http TestGuard_NoRetry || rc=$?; [ $rc -ne 0 ] && exit $rc
guard_run internal/pipe/artifactory artifactory http TestGuard_NoRetry || rc=$?; [ $rc -ne 0 ] && exit $rc
guard_run internal/pipe/blob blob blob TestGuard_NoRetry || rc=$?; exit $rc
