#!/bin/bash
source /guard/probes/lib.sh
run_gc
if ! grep -q "brokenDocLink:" "$OUT"; then echo "go-critic check -enable brokenDocLink ./... reported no brokenDocLink diagnostic at all on a package with unresolvable doc links; checker not registered or not producing output. Output: $(head -c 300 $OUT | head -3)"; exit 1; fi
finish
