#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "semver ordering with optional v prefix, prerelease before release",
  "values": [
   "v1.9.0",
   "1.10.0",
   "v2.0.0-rc.1",
   "2.0.0",
   "v2.0.1"
  ]
 },
 {
  "name": "invalid semver forms are untyped natural strings (after typed values)",
  "values": [
   "v1.9.0",
   "1.10.0",
   "1.2.x",
   "abc",
   "v1.2",
   "v1.2.3.4"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
