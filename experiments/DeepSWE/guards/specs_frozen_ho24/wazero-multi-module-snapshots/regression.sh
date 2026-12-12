#!/bin/bash
# Runs the existing tests of the packages the task touches (experimental/... incl. the new snapshot package
# if present, and api/), writing <package>::<Test> for every passing (sub)test to $1.
out=${1:?usage: regression.sh <out_file>}
: > "$out"
cd /app || exit 2
tmp=$(mktemp -d)
GOPROXY=off go test -json -count=1 -timeout 1000s ./experimental/... ./api/... > "$tmp/reg.json" 2> "$tmp/reg.err"
grep -E '"Action":"pass"' "$tmp/reg.json" | grep -E '"Test":"' \
  | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/\1::\2/' | sort -u > "$out"
n=$(wc -l < "$out")
echo "regression: $n passing tests; failing: $(grep -cE '"Action":"fail".*"Test":"' "$tmp/reg.json")"
grep -E '"Action":"fail"' "$tmp/reg.json" | grep -E '"Test":"' | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/FAIL \1::\2/' | head -20
if [ "$n" -eq 0 ]; then tail -5 "$tmp/reg.err"; exit 2; fi
exit 0
