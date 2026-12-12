#!/bin/bash
# See probes/go/R16.go.txt for what is checked.
. /guard/probes/lib.sh
run_go_probe --no-common --race R16
