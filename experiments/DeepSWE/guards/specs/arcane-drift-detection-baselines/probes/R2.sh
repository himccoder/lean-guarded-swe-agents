#!/bin/bash
source /guard/probes/lib.sh
guard_gotest R2 internal/database R2.go.txt TestGuardR2
