#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "untyped natural strings keep natural order",
  "values": [
   "a2",
   "a10",
   "a100",
   "b1",
   "node-1",
   "node-2"
  ]
 },
 {
  "name": "natural order of digit runs",
  "values": [
   "node-1",
   "node-2",
   "node-10",
   "node-11",
   "node-100"
  ]
 },
 {
  "name": "identical label values fall back to full label set order",
  "args": [
   "l"
  ],
  "rows": [
   {
    "id": "2",
    "l": "a"
   },
   {
    "id": "1",
    "l": "a"
   },
   {
    "id": "3",
    "l": "b"
   }
  ],
  "expect": [
   "1",
   "2",
   "3"
  ],
  "desc": true
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
