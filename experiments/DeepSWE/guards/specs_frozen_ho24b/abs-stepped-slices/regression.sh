#!/bin/bash
# Runs the repo's existing Go tests (all packages) and records the IDs of the passing tests.
OUT="$1"
cd /app || exit 2
export PATH="$(go env GOPATH)/bin:$PATH"
J="${GUARD_TMP:-/tmp}/reg.json"
timeout 800 go test -json -count=1 ./... > "$J" 2>"$J.err"
if ! grep -q '"Action":"pass"' "$J"; then
  echo "no test passed; go test output: $(head -c 300 "$J.err")"
  exit 2
fi
grep '"Action":"pass"' "$J" | grep '"Test":"' \
  | sed -e 's/.*"Package":"github.com\/abs-lang\/abs\/\{0,1\}\([^"]*\)","Test":"\([^"]*\)".*/\1::\2/' | sort -u > "$OUT"
exit 0
