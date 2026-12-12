#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R1 internal/models R1.go.txt TestGuardR1
