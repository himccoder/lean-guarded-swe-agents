#!/bin/bash
if [ "$(cat "$GUARD_SHARED/build.status" 2>/dev/null)" != "0" ]; then echo "build of @optique/core failed; see R0"; exit 2; fi
cd /guard/probes && exec node r11.mjs
