#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R12 internal/huma/handlers R12.go.txt TestGuardR12 h_helpers.go.txt
