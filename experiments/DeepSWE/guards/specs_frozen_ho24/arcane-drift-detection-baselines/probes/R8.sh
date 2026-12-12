#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R8 internal/services R8.go.txt TestGuardR8 svc_helpers.go.txt
