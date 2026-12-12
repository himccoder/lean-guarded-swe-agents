#!/bin/bash
# Shared helper. Usage: guard_gotest <id> <pkgdir relative to /app/backend> <go-test-file in /guard/probes> <TestName> [extra helper files...]
# Copies the Go test file(s) into the package dir as zz_guard_<id>_*_test.go, runs only that test, removes them on exit.
# Exit: 0 holds; 1 violated (incl. interface mismatch compile errors located in our test file); 2 no information.
guard_gotest() {
  local id="$1" pkg="$2" src="$3" name="$4"; shift 4
  local dest="/app/backend/$pkg"
  local files=()
  cp "/guard/probes/$src" "$dest/zz_guard_${id}_test.go" || exit 2
  files+=("$dest/zz_guard_${id}_test.go")
  local h
  for h in "$@"; do
    cp "/guard/probes/$h" "$dest/zz_guard_${id}_$(basename "$h" .go.txt)_test.go" || exit 2
    files+=("$dest/zz_guard_${id}_$(basename "$h" .go.txt)_test.go")
  done
  trap 'rm -f "${files[@]}"' EXIT
  export PATH="$(go env GOPATH)/bin:$PATH"
  cd /app/backend || exit 2
  local out="$GUARD_TMP/gotest_${id}.out"
  timeout 280 go test "./$pkg" -run "^${name}\$" -count=1 >"$out" 2>&1
  local rc=$?
  if [ $rc -eq 0 ]; then exit 0; fi
  if [ $rc -eq 124 ]; then echo "probe timed out"; exit 2; fi
  # compile errors?
  if grep -q '\[build failed\]\|\[setup failed\]\|^# ' "$out" && ! grep -q -- '--- FAIL\|^panic:' "$out"; then
    local errl
    errl=$(grep -E '\.go:[0-9]+:[0-9]+:' "$out")
    if [ -n "$errl" ] && ! echo "$errl" | grep -v 'zz_guard_' | grep -q .; then
      echo "interface mismatch (does not compile against the interface the task specifies):"
      echo "$errl" | sed 's#.*zz_guard_[A-Za-z0-9_]*_test.go:##' | head -4
      exit 1
    fi
    echo "build problem outside the probe (not necessarily a violation):"
    head -4 "$out"
    exit 2
  fi
  if grep -q 'VIOLATION' "$out"; then
    grep 'VIOLATION' "$out" | sed 's/^[[:space:]]*//; s/.*VIOLATION: //' | head -5
    exit 1
  fi
  if grep -q '^panic:' "$out"; then
    echo "panic while exercising the feature:"
    grep -A6 '^panic:' "$out" | grep -v 'zz_guard' | head -4
    exit 1
  fi
  if grep -q 'PROBE_ERROR' "$out"; then
    grep PROBE_ERROR "$out" | head -3; exit 2
  fi
  echo "go test failed:"; head -5 "$out"; exit 2
}
