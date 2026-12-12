#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "durations ordered by magnitude, incl. signed and scientific coefficients",
  "values": [
   "-5m",
   "30s",
   "5m",
   "1e3s",
   "1h"
  ]
 },
 {
  "name": "duration magnitudes with more precision than float64",
  "values": [
   "123456789012345678901234567890s",
   "1.23456789012345678901234567891e29s"
  ]
 },
 {
  "name": "numbers before durations, durations before bytes",
  "values": [
   "99999",
   "30s",
   "1h",
   "1KB"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
