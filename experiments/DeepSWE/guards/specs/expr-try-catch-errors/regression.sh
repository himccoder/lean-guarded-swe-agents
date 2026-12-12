#!/bin/bash
# Runs the repo's whole Go test suite (`go test ./...`, about 2 minutes) and writes one
# "<package>::<Test/subtest>" line per passing test to $1.
out="$1"
[ -n "$out" ] || { echo "usage: regression.sh <out_file>"; exit 2; }
tmp=$(mktemp -d)
cd /app || exit 2
go test -json -count=1 ./... > "$tmp/gotest.json" 2> "$tmp/gotest.err"
echo "go test exit status: $?"
sed -n 's/^{"Time":"[^"]*","Action":"pass","Package":"\([^"]*\)","Test":"\(\([^"\\]\|\\.\)*\)".*$/\1::\2/p' "$tmp/gotest.json" | sort -u > "$out"
n=$(wc -l < "$out" | tr -d ' ')
echo "passing tests recorded: $n"
grep '"Action":"fail"' "$tmp/gotest.json" | grep -o '"Package":"[^"]*","Test":"[^"]*"' | head -n 10
if [ "$n" -eq 0 ]; then
  echo "no passing tests recorded"; tail -n 20 "$tmp/gotest.err"; exit 2
fi
exit 0
