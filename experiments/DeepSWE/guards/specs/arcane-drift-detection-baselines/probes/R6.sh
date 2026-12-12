#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R6 internal/services R6.go.txt TestGuardR6 svc_helpers.go.txt
