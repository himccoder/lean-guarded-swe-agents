#!/bin/bash
# R25: -action-pinning-level overrides the configured level (stricter and less strict).
. /guard/probes/lib.sh
new_proj p1
set_config "action-pinning: {level: semver}" <<'EOF'
action-pinning:
  level: semver
EOF
step s_semver "acme/tool@v1.2.3"
step s_sha "acme/tool@$SHA40"
reuse r_semver "acme/wf/.github/workflows/ci.yml@v1.2.3"
lint -action-pinning-level commit-sha
expect_flag s_semver "CLI level commit-sha overrides config level semver"
expect_clean s_sha "commit-sha satisfied"
expect_flag r_semver "CLI level commit-sha overrides config level semver"
new_proj p2
set_config "action-pinning: {level: commit-sha}" <<'EOF'
action-pinning:
  level: commit-sha
EOF
step s_mm "acme/tool@v1.2"
step s_major "acme/tool@v1"
lint -action-pinning-level=major-minor
expect_clean s_mm "CLI level major-minor overrides config level commit-sha"
expect_flag s_major "major-minor still requires vMAJOR.MINOR"
finish
