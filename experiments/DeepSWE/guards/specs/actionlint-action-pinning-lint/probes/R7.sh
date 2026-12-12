#!/bin/bash
# R7: levels are ordered; a ref satisfying a stricter level satisfies the less strict ones.
. /guard/probes/lib.sh
new_proj p_mm
set_config "action-pinning: {level: major-minor}" <<'EOF'
action-pinning:
  level: major-minor
EOF
step s_semver "acme/tool@v1.2.3"
step s_pre "acme/tool@v1.2.3-beta.1"
step s_sha "acme/tool@$SHA40"
reuse r_sha "acme/wf/.github/workflows/ci.yml@$SHA40"
reuse r_semver "acme/wf/.github/workflows/ci.yml@v1.2.3"
step control "acme/tool@main"
lint
expect_flag control "control: mutable ref must be flagged"
expect_clean s_semver "semver ref satisfies major-minor"
expect_clean s_pre "semver prerelease ref satisfies major-minor"
expect_clean s_sha "commit SHA satisfies major-minor"
expect_clean r_sha "commit SHA satisfies major-minor"
expect_clean r_semver "semver ref satisfies major-minor"
new_proj p_semver
set_config "action-pinning: {level: semver}" <<'EOF'
action-pinning:
  level: semver
EOF
step s_sha "acme/tool@$SHA40"
reuse r_sha "acme/wf/.github/workflows/ci.yml@$SHA40"
step control "acme/tool@v1.2"
lint
expect_flag control "control: v1.2 must be flagged at semver"
expect_clean s_sha "commit SHA satisfies semver"
expect_clean r_sha "commit SHA satisfies semver"
finish
