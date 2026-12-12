#!/bin/bash
# R10: `action-pinning: {}` enables the rule.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {}" <<'EOF'
action-pinning: {}
EOF
step s_main "acme/tool@main"
step s_latest "acme/tool@latest"
step s_co "actions/checkout@v4"
reuse r_main "acme/wf/.github/workflows/ci.yml@main"
lint
expect_flag s_main "branch ref"
expect_flag s_latest "mutable ref"
expect_flag s_co "major-only tag is not semver"
expect_flag r_main "branch ref"
finish
