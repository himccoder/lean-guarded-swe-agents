#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "leading-whitespace values, natural order among themselves",
  "values": [
   " 2",
   " 10",
   " a2",
   " a10"
  ]
 },
 {
  "name": "leading-whitespace values that look like +Inf/duration sort before all typed values",
  "values": [
   " 1h",
   " +Inf",
   "+Inf",
   "-5",
   "1h"
  ]
 },
 {
  "name": "leading-whitespace value sorts before untyped strings",
  "values": [
   " zzz",
   "abc"
  ]
 },
 {
  "name": "leading-whitespace value sorts before the empty value",
  "values": [
   " zzz",
   ""
  ]
 },
 {
  "name": "leading-whitespace number is not parsed as a number",
  "values": [
   " 5",
   " 100",
   "+Inf",
   "3"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
