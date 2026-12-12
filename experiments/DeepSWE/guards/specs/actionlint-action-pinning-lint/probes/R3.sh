#!/bin/bash
# R3: level major-minor requires vMAJOR.MINOR (step actions and reusable workflows).
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {level: major-minor}" <<'EOF'
action-pinning:
  level: major-minor
EOF
step s_main "acme/tool@main"
step s_major "acme/tool@v4"
step s_mm "acme/tool@v4.1"
step s_mm2 "acme/tool@v10.20"
reuse r_major "acme/wf/.github/workflows/ci.yml@v1"
reuse r_mm "acme/wf/.github/workflows/ci.yml@v1.2"
lint
expect_flag s_main "branch name is not vMAJOR.MINOR"
expect_flag s_major "major-only version is not vMAJOR.MINOR"
expect_clean s_mm "satisfies vMAJOR.MINOR"
expect_clean s_mm2 "satisfies vMAJOR.MINOR"
expect_flag r_major "major-only version is not vMAJOR.MINOR"
expect_clean r_mm "satisfies vMAJOR.MINOR"
finish
