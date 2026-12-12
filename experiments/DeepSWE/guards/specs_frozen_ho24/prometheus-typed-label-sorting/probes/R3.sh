#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "numeric parsing: exponents, plus sign, ordered by value",
  "values": [
   "-5",
   "-1e-1",
   "0",
   "1e-1",
   "2.5",
   "1e3",
   "+2e3",
   "1E4"
  ]
 },
 {
  "name": "+Inf first, finite, then -Inf; bare exponent and NaN are untyped and sort last",
  "values": [
   "+Inf",
   "-1",
   "5",
   "-Inf",
   "1e",
   "NaN",
   "abc"
  ]
 },
 {
  "name": "bare exponent marker with sign is not numeric",
  "values": [
   "7",
   "1e+",
   "1e-"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
