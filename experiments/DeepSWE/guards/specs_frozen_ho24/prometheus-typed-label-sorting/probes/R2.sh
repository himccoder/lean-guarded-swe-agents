#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "class order +Inf, finite, -Inf, duration, bytes, semver, IP, CIDR, timestamp, untyped",
  "values": [
   " 9",
   " 10",
   "+Inf",
   "-5",
   "0",
   "2.5",
   "1e3",
   "+2e3",
   "1E4",
   "-Inf",
   "-5m",
   "30s",
   "5m",
   "1e3s",
   "1h",
   "1KB",
   "1MB",
   "2e3KB",
   "1GB",
   "1.2.3",
   "v1.10.0",
   "2.0.0-rc.1",
   "2.0.0",
   "10.0.0.1",
   "192.168.1.1",
   "::1",
   "::ffff:1.2.3.4",
   "10.0.0.0/8",
   "10.0.0.0/16",
   "192.168.0.0/16",
   "2023-12-31T23:59:59Z",
   "2024-01-01T00:00:00Z",
   "1e",
   "NaN",
   "abc"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
