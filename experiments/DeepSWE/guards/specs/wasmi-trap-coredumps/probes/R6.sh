#!/bin/bash
# See spec.json requirement R6. Scenario: probes/guard_name.rs (built and run by probes/setup.sh).
source "$(dirname "$0")/lib.sh"
need name
check R6
