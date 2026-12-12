#!/bin/bash
# usage: bash run_node.sh <probe-id>   (runs probes/<probe-id>.mjs from /app with the repo's tsx loader)
d="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd /app || { echo "cannot cd /app"; exit 2; }
timeout 200 node --conditions=ark-ts --import=tsx "$d/$1.mjs"
rc=$?
case $rc in
	0 | 1 | 2) exit $rc ;;
	124) echo "probe $1 timed out after 200s (no information)"; exit 2 ;;
	*) echo "probe $1: node exited with code $rc (no information)"; exit 2 ;;
esac
