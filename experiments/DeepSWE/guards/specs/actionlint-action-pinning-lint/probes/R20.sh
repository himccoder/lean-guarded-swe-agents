#!/bin/bash
# R20: denials take precedence over allowances: a denied entry that is also allowed is still checked.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {allowed-owners: [acme], denied-actions: [acme/risky], allowed-actions: [corp/tool], denied-owners: [corp]}" <<'EOF'
action-pinning:
  allowed-owners: [acme]
  denied-actions: [acme/risky]
  allowed-actions: [corp/tool]
  denied-owners: [corp]
EOF
step s_risky "acme/risky@main"
step s_safe "acme/safe@main"
step s_corp "corp/tool@main"
lint
expect_flag s_risky "acme/risky is denied, beats allowed owner acme"
expect_clean s_safe "acme is allowed, acme/safe not denied"
expect_flag s_corp "owner corp is denied, beats allowed action corp/tool"
finish
