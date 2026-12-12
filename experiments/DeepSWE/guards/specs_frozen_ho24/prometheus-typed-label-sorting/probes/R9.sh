#!/bin/bash
source /guard/probes/lib.sh
cat > "$GUARD_TMP/cases.json" <<'JSON'
[
 {
  "name": "CIDRs: equal network address -> smaller prefix first; IPv4 before IPv6",
  "values": [
   "10.0.0.0/8",
   "10.0.0.0/16",
   "10.0.0.0/24",
   "10.0.1.0/24",
   "192.168.0.0/16",
   "::/0",
   "2001:db8::/32",
   "2001:db8::/48"
  ]
 },
 {
  "name": "IP before CIDR before timestamp",
  "values": [
   "::1",
   "10.0.0.0/8",
   "2024-01-01T00:00:00Z"
  ]
 }
]
JSON
guard_run_cases "$GUARD_TMP/cases.json"
