#!/bin/bash
out="$1"
cd /app || exit 2
tmp=$(mktemp)
go test -count=1 -json ./... > "$tmp" 2>/dev/null
grep -q '"Action"' "$tmp" || { echo "go test produced no output"; exit 2; }
# one ID per passing test: <package>::<Test/Sub>
grep '"Action":"pass"' "$tmp" | grep '"Test":' | sed -E 's/.*"Package":"([^"]*)".*"Test":"([^"]*)".*/\1::\2/' | sort -u > "$out"
rm -f "$tmp"
exit 0
