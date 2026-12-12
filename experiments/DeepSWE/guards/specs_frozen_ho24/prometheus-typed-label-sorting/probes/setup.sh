#!/bin/bash
# Build the guard test binary into $GUARD_SHARED (harness is placed in-tree temporarily).
cd /app || exit 2
F=promql/promqltest/zz_guard_sort_test.go
trap 'rm -f /app/$F' EXIT
cp /guard/probes/guard_sort_test.go.txt /app/$F
go test -c -o "$GUARD_SHARED/guard.test" ./promql/promqltest > "$GUARD_SHARED/build.log" 2>&1 || { cat "$GUARD_SHARED/build.log" | tail -20; exit 2; }
exit 0
