#!/bin/bash
# Existing tests of the root package around event listeners, the commit pipeline, batches, WAL and metrics.
out=$1
cd /app
export GOFLAGS=-mod=mod GOPROXY=off GOTOOLCHAIN=local
unset GOFLAGS; export GOPROXY=off GOTOOLCHAIN=local
PAT='^(TestEventListener.*|TestMakeLogging.*|TestTee.*|TestWriteStallEvents|TestBatch.*|TestIndexedBatch.*|TestFlushableBatch.*|TestCommit.*|TestLargeBatch|TestDBConcurrentCommitCompactFlush|TestDBApply.*|TestMetrics.*|TestDisableWAL.*|TestOpenWALReplay.*|TestWALReplay.*|TestSyncWait.*|TestDBClose.*|TestClose.*)$'
log=$(mktemp)
go test -json -count=1 -timeout 800s -run "$PAT" . >"$log" 2>"$log.err"
rc=$?
if ! grep -q '"Action":"pass"' "$log"; then
  echo "regression: no test passed (build failure?)" >&2; head -n 5 "$log.err" >&2; head -c 600 "$log" >&2; exit 2
fi
# one ID per passing test (top level and subtests): pebble::<TestName>
grep '"Action":"pass"' "$log" | grep '"Test":' | sed -e 's/.*"Test":"\([^"]*\)".*/pebble::\1/' | sort -u > "$out"
exit 0
