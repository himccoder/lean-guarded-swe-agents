#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "bytes ordered by magnitude, incl. signed and scientific coefficients",
  "values": [
   "-1KB",
   "1KB",
   "1MB",
   "2e3KB",
   "1GB"
  ]
 },
 {
  "name": "byte magnitudes with more precision than float64",
  "values": [
   "123456789012345678901234567890KB",
   "1.23456789012345678901234567891e29KB"
  ]
 },
 {
  "name": "bytes before semver values",
  "values": [
   "1KB",
   "1.2.3"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
