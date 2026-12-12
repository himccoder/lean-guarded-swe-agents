#!/bin/bash
# R28: -action-pinning-level enables the rule when it would otherwise be disabled
# (no config file; `action-pinning: null`).
. /guard/probes/lib.sh
new_proj p1
step s_main "acme/tool@main"
step s_mm "acme/tool@v1.2"
step s_semver "acme/tool@v1.2.3"
reuse r_main "acme/wf/.github/workflows/ci.yml@main"
lint -action-pinning-level semver
expect_flag s_main "CLI flag enables the rule"
expect_flag s_mm "CLI level semver"
expect_clean s_semver "semver satisfied"
expect_flag r_main "CLI flag enables the rule"
new_proj p2
set_config "action-pinning: null" <<'EOF'
action-pinning: null
EOF
step s_semver "acme/tool@v1.2.3"
step s_sha "acme/tool@$SHA40"
lint -action-pinning-level commit-sha
expect_flag s_semver "CLI flag enables the rule at level commit-sha"
expect_clean s_sha "commit-sha satisfied"
finish
