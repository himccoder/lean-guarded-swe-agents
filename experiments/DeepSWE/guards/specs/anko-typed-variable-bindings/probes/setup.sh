#!/bin/bash
# Builds a tiny runner (separate module, replace => /app) into $GUARD_SHARED.
mkdir -p "$GUARD_SHARED/runner_src"
cp /guard/probes/runner_main.go.txt "$GUARD_SHARED/runner_src/main.go"
cat > "$GUARD_SHARED/runner_src/go.mod" <<EOT
module guardrunner

go 1.13

require github.com/mattn/anko v0.0.0

replace github.com/mattn/anko => /app
EOT
cd "$GUARD_SHARED/runner_src" || exit 0
rm -f "$GUARD_SHARED/runner" "$GUARD_SHARED/build_failed"
if GOFLAGS=-mod=mod GOPROXY=off GOCACHE=${GOCACHE:-$GUARD_SHARED/gocache} go build -o "$GUARD_SHARED/runner" . > "$GUARD_SHARED/build.log" 2>&1; then
  echo built
else
  touch "$GUARD_SHARED/build_failed"; echo "build failed"; tail -20 "$GUARD_SHARED/build.log"
fi
exit 0
