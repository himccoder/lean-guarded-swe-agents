#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "equal numeric values: natural order of the original strings",
  "values": [
   "+Inf",
   "10",
   "10.0"
  ]
 },
 {
  "name": "equal durations: natural order of the original strings",
  "values": [
   "5m",
   "300s",
   "1h"
  ]
 },
 {
  "name": "equal numeric values, exponent form",
  "values": [
   "1e1",
   "10",
   "1e3"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
