#!/bin/bash
# Registration conventions: every checker must carry exactly one category tag etc. (existing TestTags)
cd /app || exit 2
export GOFLAGS=-mod=mod GOTOOLCHAIN=local GOPROXY=off
out=$(go test -count=1 ./checkers -run 'TestTags$' 2>&1); rc=$?
if [ $rc -eq 0 ]; then exit 0; fi
if echo "$out" | grep -qE 'FAIL: TestTags|--- FAIL|expected to have 1 category|unknown tag'; then
  echo "go test ./checkers -run TestTags failed: $(echo "$out" | grep -E 'checker|FAIL' | head -3)"; exit 1
fi
echo "go test ./checkers did not run cleanly: $(echo "$out" | head -3)"; exit 1
