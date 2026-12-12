#!/bin/bash
# Without the analyze tag the new symbols must not compile. The package itself must still build (R0 reports otherwise).
. /guard/probes/lib.sh
zg_build_ok plain || { echo "package does not build without tags (see R0)"; exit 2; }
f=/app/zz_guard_R2_test.go
trap "rm -f $f" EXIT
{ sed "s/ZGID/R2/g" /guard/probes/R2.go.txt; sed "s/ZGID/R2/g" /guard/probes/common.go.txt; } > $f
cd /app
out=$(timeout 280 go test -v -count=1 -vet=off -gcflags=-e -run '^TestZGR2_R2$' . 2>&1)
rm -f $f
if ! echo "$out" | grep -q 'zz_guard_R2_test.go'; then
  # either it compiled (then every symbol compiles untagged) or the package failed elsewhere
  if echo "$out" | grep -q '\[build failed\]\|^# github.com'; then echo "package under test failed to compile for another reason: $(echo "$out" | head -n 2 | tr '\n' ' ')"; exit 2; fi
  echo "all new symbols (ConflictType, Severity, ..., Parser.Analyze) compile without -tags analyze; they must be analyze-tagged"
  exit 1
fi
bad=""
for n in ConflictType Severity ConflictLocation Conflict AnalysisReport ConflictFirstFirst ConflictFirstFollow ConflictUnreachable SeverityWarning SeverityError SuppressConflictType; do
  echo "$out" | grep -Eq "undefined: participle\.$n( |\$)|undefined: participle\.$n\$" || bad="$bad participle.$n"
done
for n in Analyze AnalyzeWithOptions; do
  echo "$out" | grep -Eq "p\.$n undefined" || bad="$bad Parser.$n"
done
if [ -n "$bad" ]; then
  echo "without -tags analyze these symbols still compile (they must not):$bad"
  exit 1
fi
exit 0
