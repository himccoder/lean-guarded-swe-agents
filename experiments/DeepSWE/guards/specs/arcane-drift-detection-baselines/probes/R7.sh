#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R7 internal/services R7.go.txt TestGuardR7 svc_helpers.go.txt
