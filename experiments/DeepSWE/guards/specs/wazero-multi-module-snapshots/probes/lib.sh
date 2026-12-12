#!/bin/bash
# Shared runner for the Go probes of wazero-multi-module-snapshots.
# run_go_probe [--no-common] [--race] <ID>
#   Copies probes/go/common.go.txt (unless --no-common) and probes/go/<ID>.go.txt into a temporary package
#   /app/zz_guard_<ID>_pkg (removed on exit), runs `go test` on it and maps the result to the probe contract:
#   0 = holds, 1 = violated (VIOLATION lines / panic / missing or mismatched API), 2 = could not evaluate.
run_go_probe() {
  local common=1 race=0
  while [ "${1:-}" = --no-common ] || [ "${1:-}" = --race ]; do
    [ "$1" = --no-common ] && common=0
    [ "$1" = --race ] && race=1
    shift
  done
  local id=$1; shift
  local pkg=zz_guard_${id}_pkg
  local dir=/app/$pkg
  local out=${GUARD_TMP:-/tmp}/go_test_${id}.out
  rm -rf "$dir"
  trap 'rm -rf "'"$dir"'"' EXIT
  mkdir -p "$dir" || { echo "could not create probe dir"; exit 2; }
  if [ $common = 1 ]; then cp /guard/probes/go/common.go.txt "$dir/zz_guard_${id}_common_test.go" || exit 2; fi
  cp "/guard/probes/go/${id}.go.txt" "$dir/zz_guard_${id}_test.go" || exit 2
  local rc=1
  if [ $race = 1 ]; then
    (cd /app && GOPROXY=off go test -race -count=1 -timeout 200s "./$pkg/") > "$out" 2>&1
    rc=$?
    # The race detector may be unusable (no cgo, unsupported platform/emulation): fall back to a plain run.
    if [ $rc -ne 0 ] && ! grep -qE 'VIOLATION: |WARNING: DATA RACE|^panic: |^fatal error: |\[build failed\]|^# ' "$out" \
       && grep -qiE 'ThreadSanitizer|race detector|requires cgo|-race is not supported' "$out"; then
      race=0
    fi
  fi
  if [ $race = 0 ]; then
    (cd /app && GOPROXY=off go test -count=1 -timeout 200s "./$pkg/") > "$out" 2>&1
    rc=$?
  fi
  if [ $rc -eq 0 ]; then exit 0; fi
  if grep -q 'GUARD_SETUP_ERROR' "$out"; then
    grep 'GUARD_SETUP_ERROR' "$out" | head -3
    exit 2
  fi
  if grep -q 'VIOLATION: ' "$out"; then
    grep -o 'VIOLATION: .*' "$out" | sed 's/^VIOLATION: //' | head -5
    exit 1
  fi
  if grep -qE 'WARNING: DATA RACE' "$out"; then
    echo "data race detected by 'go test -race' while calling experimental/snapshot APIs concurrently (they must be safe for concurrent use):"
    grep -A12 'WARNING: DATA RACE' "$out" | grep -E 'experimental/snapshot|^  [a-zA-Z]' | grep -v zz_guard | head -4
    exit 1
  fi
  if grep -q '^panic: test timed out' "$out"; then
    echo "the probe's calls into experimental/snapshot did not finish within 200s (possible deadlock, e.g. a Coordinator method re-acquiring a lock it already holds); stuck in:"
    grep -E '^github.com/tetratelabs/wazero/experimental/snapshot' "$out" | head -2
    exit 1
  fi
  if grep -qE '^(panic: |fatal error: )' "$out"; then
    echo "the probe crashed inside the experimental/snapshot code path:"
    grep -E '^(panic: |fatal error: )' "$out" | head -1
    grep -E '^github.com/tetratelabs/wazero/experimental' "$out" | head -2
    exit 1
  fi
  if grep -qE '\[(build|setup) failed\]|^# ' "$out"; then
    # Compile errors in the probe file (API missing / signature mismatch) or in experimental/snapshot.
    local errs
    if grep -qE 'no required module provides package github.com/tetratelabs/wazero/experimental/snapshot|package github.com/tetratelabs/wazero/experimental/snapshot is not in std|cannot find package .*experimental/snapshot' "$out"; then
      echo "package github.com/tetratelabs/wazero/experimental/snapshot (directory experimental/snapshot) does not exist or has no Go files"
      exit 1
    fi
    errs=$(grep -E '(zz_guard_[A-Za-z0-9]+_test\.go|experimental/[a-z_/]+\.go|no required module provides|cannot find package|is not in std|import cycle)' "$out" \
           | grep -vE '^#|go get |to add it:' | sed -E 's#^[^ ]*/(zz_guard_[A-Za-z0-9]+_test\.go)#probe:\1#; s#/app/##g; s#^[[:space:]]+##' | head -4)
    if [ -n "$errs" ]; then
      echo "a test using the API required by the task (package github.com/tetratelabs/wazero/experimental/snapshot) does not compile:"
      echo "$errs"
      exit 1
    fi
    echo "probe build failed for an unrelated reason:"; grep -v '^#' "$out" | head -3
    exit 2
  fi
  echo "probe could not be evaluated (go test exit $rc):"; tail -3 "$out"
  exit 2
}
