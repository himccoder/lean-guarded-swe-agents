#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "numeric values equal as float64 but different in exact value",
  "values": [
   "100000.00000000000001",
   "1.00000000000000000002e5"
  ]
 },
 {
  "name": "magnitudes beyond float64 range keep their order and stay finite",
  "values": [
   "-1e401",
   "-1e400",
   "-1e308",
   "0",
   "1e308",
   "1e400",
   "1e401"
  ]
 },
 {
  "name": "big integer digits",
  "values": [
   "123456789012345678901234567890",
   "1.23456789012345678901234567891e29"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
