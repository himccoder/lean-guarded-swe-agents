#!/bin/bash
# Wiring: Services.DriftDetection fields (bootstrap + huma) compile; job/handler/service are constructed in the bootstrap files.
source /guard/probes/lib.sh
cd /app/backend || exit 2
msgs=()
chk() { # file pattern description
  if ! grep -q -- "$2" "$1" 2>/dev/null; then msgs+=("$3"); fi
}
chk internal/bootstrap/services_bootstrap.go 'NewDriftDetectionService(' "backend/internal/bootstrap/services_bootstrap.go does not call NewDriftDetectionService (service not initialized)"
chk internal/bootstrap/services_bootstrap.go 'DriftDetection' "backend/internal/bootstrap/services_bootstrap.go has no DriftDetection field"
chk internal/bootstrap/jobs_bootstrap.go 'NewDriftDetectionJob(' "backend/internal/bootstrap/jobs_bootstrap.go does not create/register NewDriftDetectionJob"
chk internal/bootstrap/router_bootstrap.go 'NewComplianceHandler(' "backend/internal/bootstrap/router_bootstrap.go does not register the compliance routes (NewComplianceHandler/RegisterRoutes)"
chk internal/bootstrap/router_bootstrap.go 'DriftDetection' "backend/internal/bootstrap/router_bootstrap.go does not pass DriftDetection into the huma Services"
chk internal/huma/huma.go 'DriftDetection' "backend/internal/huma/huma.go Services struct has no DriftDetection field"
if [ ${#msgs[@]} -gt 0 ]; then
  printf '%s\n' "${msgs[@]}" | head -5
  exit 1
fi
out=$( (guard_gotest R14 internal/bootstrap R14.go.txt TestGuardR14) 2>&1 ); rc=$?
echo "$out"
exit $rc
