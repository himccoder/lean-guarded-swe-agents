#!/bin/bash
# R18: allowed lists (owners and actions) merge by union across global and all matching per-path configs.
. /guard/probes/lib.sh
new_proj p
set_config "global allowed-owners [alpha], allowed-actions [delta/tool]; paths pp_*.yml: allowed-owners [beta], allowed-actions [epsilon/tool]; paths **/pp_multi*.yml: allowed-owners [gamma]" <<'EOF'
action-pinning:
  allowed-owners: [alpha]
  allowed-actions: [delta/tool]
paths:
  .github/workflows/pp_*.yml:
    action-pinning:
      allowed-owners: [beta]
      allowed-actions: [epsilon/tool]
  "**/pp_multi*.yml":
    action-pinning:
      allowed-owners: [gamma]
EOF
step pp_alpha "alpha/x@main"
step pp_beta "beta/x@main"
step pp_delta "delta/tool@main"
step pp_eps "epsilon/tool@main"
step pp_gamma "gamma/x@main"
step pp_multi_beta "beta/x@main"
step pp_multi_gamma "gamma/x@main"
step pp_multi_alpha "alpha/x@main"
step other_alpha "alpha/x@main"
step other_delta "delta/tool@main"
step other_beta "beta/x@main"
step other_eps "epsilon/tool@main"
lint
expect_clean pp_alpha "global allowed owner also applies in per-path file"
expect_clean pp_beta "per-path allowed owner"
expect_clean pp_delta "global allowed action also applies in per-path file"
expect_clean pp_eps "per-path allowed action"
expect_flag pp_gamma "gamma is allowed only for pp_multi*.yml"
expect_clean pp_multi_beta "union over both matching per-path configs"
expect_clean pp_multi_gamma "union over both matching per-path configs"
expect_clean pp_multi_alpha "union with global"
expect_clean other_alpha "global allowed owner"
expect_clean other_delta "global allowed action"
expect_flag other_beta "per-path allowance must not apply to non-matching file"
expect_flag other_eps "per-path allowance must not apply to non-matching file"
finish
