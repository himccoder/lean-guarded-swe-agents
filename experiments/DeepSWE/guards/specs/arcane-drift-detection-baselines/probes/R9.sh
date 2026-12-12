#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R9 internal/services R9.go.txt TestGuardR9 svc_helpers.go.txt
