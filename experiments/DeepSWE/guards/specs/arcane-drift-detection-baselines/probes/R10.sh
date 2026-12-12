#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R10 internal/services R10.go.txt TestGuardR10 svc_helpers.go.txt
