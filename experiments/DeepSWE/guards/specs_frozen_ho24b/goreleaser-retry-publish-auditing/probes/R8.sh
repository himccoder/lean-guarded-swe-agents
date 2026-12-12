#!/bin/bash
cd /app
source /guard/probes/lib.sh
guard_run internal/pipe/blob blob blob "TestGuard_Transient|TestGuard_NonTransient"; exit $?
