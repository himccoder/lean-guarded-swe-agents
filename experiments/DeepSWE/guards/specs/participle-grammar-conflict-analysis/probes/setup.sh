#!/bin/bash
# Build the package without and with the analyze tag; the probes read the results ($GUARD_SHARED/*.rc/.err).
cd /app || exit 0
go build ./... >"$GUARD_SHARED/build_plain.err" 2>&1; echo $? >"$GUARD_SHARED/build_plain.rc"
go build -tags analyze ./... >"$GUARD_SHARED/build_tag.err" 2>&1; echo $? >"$GUARD_SHARED/build_tag.rc"
exit 0
