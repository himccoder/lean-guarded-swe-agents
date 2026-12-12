#!/bin/bash
# R24: a per-path `action-pinning` entry enables the rule for matching files even without a global section;
# non-matching files stay unchecked.
. /guard/probes/lib.sh
new_proj p
set_config "no global action-pinning; paths on_*.yml: {level: semver}; empty_*.yml: {}; allow_*.yml: {allowed-owners: [friend]}" <<'EOF'
paths:
  .github/workflows/on_*.yml:
    action-pinning:
      level: semver
  .github/workflows/empty_*.yml:
    action-pinning: {}
  .github/workflows/allow_*.yml:
    action-pinning:
      allowed-owners: [friend]
EOF
step on_main "acme/tool@main"
step on_ok "acme/tool@v1.2.3"
reuse on_reuse "acme/wf/.github/workflows/ci.yml@main"
step empty_main "acme/tool@main"
step allow_main "acme/tool@main"
step allow_friend "friend/tool@main"
step off_main "acme/tool@main"
reuse off_reuse "acme/wf/.github/workflows/ci.yml@main"
lint
expect_flag on_main "per-path entry enables the rule"
expect_clean on_ok "semver satisfied"
expect_flag on_reuse "per-path entry enables the rule"
expect_flag empty_main "per-path {} enables the rule"
expect_flag allow_main "per-path entry with only allowed-owners enables the rule"
expect_clean allow_friend "friend is allowed"
expect_clean off_main "rule stays disabled for files no per-path entry matches"
expect_clean off_reuse "rule stays disabled for files no per-path entry matches"
finish
