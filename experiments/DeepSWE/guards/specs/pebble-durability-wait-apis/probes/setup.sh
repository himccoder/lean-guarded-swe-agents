#!/bin/bash
# Builds one Go test binary containing every probe, in a throwaway module outside the repo
# (module "guardprobe" that `replace`s github.com/cockroachdb/pebble => /app).
# Output: $GUARD_SHARED/guard.test, or $GUARD_SHARED/BUILD_FAILED with the compiler output in build.log.
# kind of failure: ENV_FAILED (our module setup) vs BUILD_FAILED (the working tree does not build / lacks the API).
set -u
M=$GUARD_SHARED/mod
rm -rf "$M" "$GUARD_SHARED/BUILD_FAILED" "$GUARD_SHARED/ENV_FAILED" "$GUARD_SHARED/guard.test"
mkdir -p "$M"
cp /app/go.sum "$M/go.sum"
# go.mod = pebble's own go.mod (same dependency versions, all in the module cache) renamed, plus the replace.
sed -e 's#^module .*#module guardprobe#' /app/go.mod > "$M/go.mod"
printf '\nrequire github.com/cockroachdb/pebble v0.0.0\n\nreplace github.com/cockroachdb/pebble => /app\n' >> "$M/go.mod"
cp /guard/probes/guard_test.go "$M/guard_test.go"
export GOFLAGS=-mod=mod GOPROXY=off GOTOOLCHAIN=local
cd "$M"
# first: does the working tree itself build?
if ! (cd /app && GOFLAGS=-mod=readonly go build ./ >"$GUARD_SHARED/pkgbuild.log" 2>&1); then
  cp "$GUARD_SHARED/pkgbuild.log" "$GUARD_SHARED/build.log"; touch "$GUARD_SHARED/BUILD_FAILED"; exit 0
fi
if ! go test -c -o "$GUARD_SHARED/guard.test" . >"$GUARD_SHARED/build.log" 2>&1; then
  # compiler errors are in .go files; anything else is a problem of the probe environment
  if grep -q '\.go:[0-9]' "$GUARD_SHARED/build.log"; then touch "$GUARD_SHARED/BUILD_FAILED"; else touch "$GUARD_SHARED/ENV_FAILED"; fi
  exit 0
fi
exit 0
