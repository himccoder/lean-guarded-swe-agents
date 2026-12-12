#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R3 internal/services R3.go.txt TestGuardR3 svc_helpers.go.txt
