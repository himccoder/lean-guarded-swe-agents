#!/bin/bash
# R4: level semver requires vMAJOR.MINOR.PATCH, prerelease suffix allowed.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {level: semver}" <<'EOF'
action-pinning:
  level: semver
EOF
step s_main "acme/tool@main"
step s_major "acme/tool@v1"
step s_mm "acme/tool@v1.2"
step s_semver "acme/tool@v1.2.3"
step s_pre1 "acme/tool@v1.2.3-rc.1"
step s_pre2 "acme/tool@v2.0.0-beta"
reuse r_mm "acme/wf/.github/workflows/ci.yml@v1.2"
reuse r_semver "acme/wf/.github/workflows/ci.yml@v1.2.3"
reuse r_pre "acme/wf/.github/workflows/ci.yml@v1.2.3-alpha.2"
lint
expect_flag s_main "not vMAJOR.MINOR.PATCH"
expect_flag s_major "not vMAJOR.MINOR.PATCH"
expect_flag s_mm "not vMAJOR.MINOR.PATCH"
expect_clean s_semver "satisfies semver"
expect_clean s_pre1 "semver with prerelease satisfies semver"
expect_clean s_pre2 "semver with prerelease satisfies semver"
expect_flag r_mm "not vMAJOR.MINOR.PATCH"
expect_clean r_semver "satisfies semver"
expect_clean r_pre "semver with prerelease satisfies semver"
finish
