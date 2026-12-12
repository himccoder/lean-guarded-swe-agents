#!/bin/bash
# R13: when the action name itself is an expression the reference is skipped entirely
# (no error, not even the dynamic-ref error), at every level.
. /guard/probes/lib.sh
for level in commit-sha semver major-minor; do
  new_proj "p_$level"
  set_config "action-pinning: {level: $level}" <<EOF
action-pinning:
  level: $level
EOF
  step s_whole "\${{ matrix.action }}"
  step s_name_ref "\${{ matrix.action }}@main"
  step s_name_dynref "\${{ matrix.action }}@\${{ matrix.ref }}"
  step control "acme/tool@main"
  lint
  expect_flag control "control: a mutable remote ref must be flagged"
  expect_clean s_whole "action name is an expression: skip entirely"
  expect_clean s_name_ref "action name is an expression: skip entirely"
  expect_clean s_name_dynref "action name is an expression: skip entirely"
done
finish
