#!/bin/bash
# See spec.json requirement R17. Scenarios: probes/guard_main.rs (built and run by probes/setup.sh).
source "$(dirname "$0")/lib.sh"
need main
check R17
