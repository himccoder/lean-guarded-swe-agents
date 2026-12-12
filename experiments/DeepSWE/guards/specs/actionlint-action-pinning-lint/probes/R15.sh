#!/bin/bash
# R15: allowed-owners exempts that owner's actions from pinning; owner matching is case-insensitive
# (global list and per-path list).
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {allowed-owners: [Acme-Corp]}; paths: .github/workflows/pp_*.yml: {action-pinning: {allowed-owners: [MixedCase]}}" <<'EOF'
action-pinning:
  allowed-owners: [Acme-Corp]
paths:
  .github/workflows/pp_*.yml:
    action-pinning:
      allowed-owners: [MixedCase]
EOF
step s_lower "acme-corp/tool@main"
step s_upper "ACME-CORP/tool@main"
step s_same "Acme-Corp/tool@main"
step s_other "other/tool@main"
step s_prefix "acme-corp-x/tool@main"
step pp_lower "mixedcase/tool@main"
step pp_upper "MIXEDCASE/tool@main"
step pp_other "other/tool@main"
lint
expect_clean s_lower "owner acme-corp is allowed (case-insensitive)"
expect_clean s_upper "owner ACME-CORP is allowed (case-insensitive)"
expect_clean s_same "owner Acme-Corp is allowed"
expect_flag s_other "owner not allowed"
expect_flag s_prefix "owner acme-corp-x is not acme-corp"
expect_clean pp_lower "per-path allowed owner MixedCase (case-insensitive)"
expect_clean pp_upper "per-path allowed owner MixedCase (case-insensitive)"
expect_flag pp_other "owner not allowed"
finish
