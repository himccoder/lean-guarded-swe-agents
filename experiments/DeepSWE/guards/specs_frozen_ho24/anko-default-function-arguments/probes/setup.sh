#!/bin/bash
cd /app && go build -o "$GUARD_SHARED/anko" . 2>"$GUARD_SHARED/build.log" || { echo "build failed"; head -5 "$GUARD_SHARED/build.log"; exit 2; }
