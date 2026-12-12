#!/bin/bash
# R16: allowed-actions (owner/repo) exempts exactly that repository's action from pinning.
. /guard/probes/lib.sh
for level in semver commit-sha; do
  new_proj "p_$level"
  set_config "action-pinning: {level: $level, allowed-actions: [acme/deploy]}" <<EOF
action-pinning:
  level: $level
  allowed-actions: [acme/deploy]
EOF
  step s_ok "acme/deploy@main"
  step s_ok2 "acme/deploy@v1"
  step s_other "acme/other@main"
  step s_suffix "acme/deploy-x@main"
  step s_owner "other/deploy@main"
  lint
  expect_clean s_ok "acme/deploy is in allowed-actions"
  expect_clean s_ok2 "acme/deploy is in allowed-actions"
  expect_flag s_other "acme/other is not allowed"
  expect_flag s_suffix "acme/deploy-x is not acme/deploy"
  expect_flag s_owner "other/deploy is not acme/deploy"
done
finish
