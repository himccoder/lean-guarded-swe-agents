#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "RFC3339 timestamps ordered by instant (offsets, fractions)",
  "values": [
   "2024-01-01T01:00:00+02:00",
   "2023-12-31T23:59:59Z",
   "2024-01-01T00:00:00Z",
   "2024-01-01T00:00:00.5Z",
   "2024-06-01T12:00:00Z"
  ]
 },
 {
  "name": "timestamps before untyped strings",
  "values": [
   "2024-06-01T12:00:00Z",
   "2024-13-45",
   "abc"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
