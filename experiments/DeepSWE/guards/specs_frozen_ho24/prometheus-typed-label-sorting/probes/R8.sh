#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "IPv4 before IPv6; IPv4-mapped IPv6 literal counts as IPv6; numeric ordering within a family",
  "values": [
   "10.0.0.1",
   "10.0.0.9",
   "10.0.0.10",
   "192.168.1.1",
   "255.255.255.255",
   "::1",
   "::ffff:1.2.3.4",
   "2001:db8::1"
  ]
 },
 {
  "name": "semver before IP before CIDR",
  "values": [
   "1.2.3",
   "1.2.3.4",
   "10.0.0.0/8"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
