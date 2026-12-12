#!/bin/bash
cd /app
source /guard/probes/lib.sh
# smoke: retry object accepted and used by uploads and blobs (artifactories share the uploads code, covered by R2)
guard_run_r0
exit $?
