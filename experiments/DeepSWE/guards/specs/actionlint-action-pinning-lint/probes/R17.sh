#!/bin/bash
# R17 (implied): allowed-owners also exempts reusable workflow calls of that owner.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {allowed-owners: [acme]}" <<'EOF'
action-pinning:
  allowed-owners: [acme]
EOF
reuse r_ok "acme/workflows/.github/workflows/ci.yml@main"
reuse r_ok2 "ACME/workflows/.github/workflows/ci.yml@main"
reuse r_other "other/workflows/.github/workflows/ci.yml@main"
lint
expect_clean r_ok "owner acme is in allowed-owners"
expect_clean r_ok2 "owner ACME is in allowed-owners (case-insensitive)"
expect_flag r_other "owner other is not allowed"
finish
