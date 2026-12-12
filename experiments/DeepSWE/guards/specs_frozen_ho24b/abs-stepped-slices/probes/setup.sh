#!/bin/bash
# Build the abs interpreter from the working tree into $GUARD_SHARED/abs
cd /app || exit 2
export PATH="$(go env GOPATH)/bin:$PATH"
if go build -o "$GUARD_SHARED/abs" . > "$GUARD_SHARED/build.log" 2>&1; then
  echo ok > "$GUARD_SHARED/build.status"
else
  echo fail > "$GUARD_SHARED/build.status"
fi
exit 0
