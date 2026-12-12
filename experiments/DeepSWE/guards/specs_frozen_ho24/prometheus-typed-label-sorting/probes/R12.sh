#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "empty value is untyped: sorts after typed values",
  "values": [
   "5",
   "2024-01-01T00:00:00Z",
   ""
  ]
 },
 {
  "name": "empty value is not the number 0",
  "values": [
   "-1",
   "1",
   ""
  ]
 },
 {
  "name": "series missing the label behave like empty value",
  "args": [
   "l"
  ],
  "rows": [
   {
    "id": "b"
   },
   {
    "id": "c",
    "l": "7"
   },
   {
    "id": "d",
    "l": "1h"
   }
  ],
  "expect": [
   "c",
   "d",
   "b"
  ],
  "desc": true
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
