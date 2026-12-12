#!/bin/bash
# R19: denied lists merge by union across global and matching per-path configs, and a denial from any
# of them beats an allowance from any of them.
. /guard/probes/lib.sh
new_proj p
set_config "global allowed-owners [alpha, beta], denied-actions [alpha/bad], denied-owners [gamma]; paths pp_*.yml: denied-owners [beta], denied-actions [alpha/worse], allowed-owners [gamma]" <<'EOF'
action-pinning:
  allowed-owners: [alpha, beta]
  denied-actions: [alpha/bad]
  denied-owners: [gamma]
paths:
  .github/workflows/pp_*.yml:
    action-pinning:
      denied-owners: [beta]
      denied-actions: [alpha/worse]
      allowed-owners: [gamma]
EOF
step pp_alpha_bad "alpha/bad@main"
step pp_alpha_worse "alpha/worse@main"
step pp_beta "beta/x@main"
step pp_gamma "gamma/x@main"
step pp_alpha_ok "alpha/ok@main"
step other_alpha_bad "alpha/bad@main"
step other_alpha_worse "alpha/worse@main"
step other_beta "beta/x@main"
lint
expect_flag pp_alpha_bad "global denied-actions applies in per-path file"
expect_flag pp_alpha_worse "per-path denied-actions beats global allowed owner"
expect_flag pp_beta "per-path denied owner beats global allowed owner"
expect_flag pp_gamma "global denied owner beats per-path allowed owner"
expect_clean pp_alpha_ok "alpha is allowed and alpha/ok is not denied"
expect_flag other_alpha_bad "global denied-actions"
expect_clean other_alpha_worse "per-path denial must not apply to non-matching file"
expect_clean other_beta "per-path denial must not apply to non-matching file"
finish
