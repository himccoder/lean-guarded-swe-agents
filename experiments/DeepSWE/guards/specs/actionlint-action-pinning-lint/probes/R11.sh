#!/bin/bash
# R11: local refs (./...) are skipped, for steps and reusable workflow calls, at every level.
. /guard/probes/lib.sh
for level in commit-sha semver major-minor; do
  new_proj "p_$level"
  set_config "action-pinning: {level: $level}" <<EOF
action-pinning:
  level: $level
EOF
  mkdir -p "$P/.github/actions/local"
  cat > "$P/.github/actions/local/action.yml" <<'EOF'
name: local
description: local action
runs:
  using: composite
  steps:
    - run: echo hi
      shell: bash
EOF
  cat > "$P/.github/workflows/callee.yml" <<'EOF'
on: workflow_call
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
EOF
  step s_local "./.github/actions/local"
  reuse r_local "./.github/workflows/callee.yml"
  step control "acme/tool@main"
  lint
  expect_flag control "control: a mutable remote ref must be flagged"
  expect_clean s_local "local action must be skipped"
  expect_clean r_local "local reusable workflow must be skipped"
done
finish
