#!/bin/bash
# R26: -action-pinning-level does not change allow/deny lists (global or per-path).
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {level: semver, allowed-owners: [alpha], allowed-actions: [beta/tool], denied-actions: [alpha/bad]}; paths pp_*.yml: {allowed-owners: [delta]}" <<'EOF'
action-pinning:
  level: semver
  allowed-owners: [alpha]
  allowed-actions: [beta/tool]
  denied-actions: [alpha/bad]
paths:
  .github/workflows/pp_*.yml:
    action-pinning:
      allowed-owners: [delta]
EOF
step s_alpha "alpha/x@main"
step s_beta "beta/tool@main"
step s_bad "alpha/bad@main"
step s_bad_semver "alpha/bad@v1.2.3"
step s_gamma "gamma/tool@v1.2.3"
step pp_delta "delta/x@main"
lint -action-pinning-level commit-sha
expect_clean s_alpha "allowed owner stays allowed under the CLI level"
expect_clean s_beta "allowed action stays allowed under the CLI level"
expect_flag s_bad "denied action stays checked"
expect_flag s_bad_semver "denied action is checked at the CLI level commit-sha"
expect_flag s_gamma "CLI level commit-sha"
expect_clean pp_delta "per-path allowed owner stays allowed under the CLI level"
finish
