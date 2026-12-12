#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R4 internal/services R4.go.txt TestGuardR4 svc_helpers.go.txt
