#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R5 internal/services R5.go.txt TestGuardR5 svc_helpers.go.txt
