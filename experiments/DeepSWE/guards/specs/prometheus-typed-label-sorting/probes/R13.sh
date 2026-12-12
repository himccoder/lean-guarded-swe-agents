#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "multi-label: typed comparison per label, later label breaks ties",
  "args": [
   "a",
   "b"
  ],
  "rows": [
   {
    "id": "1",
    "a": "9",
    "b": "z"
   },
   {
    "id": "2",
    "a": "9",
    "b": "1h"
   },
   {
    "id": "3",
    "a": "10",
    "b": "1h"
   },
   {
    "id": "4",
    "a": "20"
   },
   {
    "id": "5",
    "a": "+Inf"
   },
   {
    "id": "6",
    "a": "1h"
   }
  ],
  "expect": [
   "5",
   "2",
   "1",
   "3",
   "4",
   "6"
  ],
  "desc": true
 },
 {
  "name": "typed-equal but different strings in first label: natural order of the originals decides",
  "args": [
   "a",
   "b"
  ],
  "rows": [
   {
    "id": "1",
    "a": "10.0",
    "b": "1"
   },
   {
    "id": "2",
    "a": "10",
    "b": "2"
   }
  ],
  "expect": [
   "2",
   "1"
  ],
  "desc": true
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
