#!/bin/bash
# Warm the Go build cache (compiles packages + their existing tests without running them) so probes fit their time limit.
export PATH="$(go env GOPATH)/bin:$PATH"
cd /app/backend || exit 0
timeout 850 go test -count=1 -run '^$' ./internal/models ./internal/database ./internal/services ./internal/huma/handlers ./pkg/scheduler ./internal/bootstrap >/dev/null 2>&1
exit 0
