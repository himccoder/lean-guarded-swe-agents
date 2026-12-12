#!/bin/bash
# Build the anko CLI from the working tree into $GUARD_SHARED.
cd /app || exit 2
go build -o "$GUARD_SHARED/anko" . 2>"$GUARD_SHARED/build.log" || { echo "build failed"; tail -5 "$GUARD_SHARED/build.log"; exit 2; }
