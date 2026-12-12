#!/bin/bash
# R32 (implied, preserve): well-formed action-pinning configs are accepted (actionlint lints, exit 0/1),
# including every level, mixed-case/hyphenated owners, repos with dots/underscores, empty lists,
# null/{} sections and per-path sections.
. /guard/probes/lib.sh
i=0
while IFS= read -r cfg; do
  i=$((i + 1))
  new_proj "p$i"
  printf '%b\n' "$cfg" > "$P/.github/actionlint.yaml"
  CFG_DESC="actionlint.yaml: $(printf '%b' "$cfg" | tr '\n' ' ' | tr -s ' ')"
  step s "acme/tool@v1.2.3"
  lint
done <<'EOF'
action-pinning: null
action-pinning: {}
action-pinning:\n  level: major-minor
action-pinning:\n  level: semver
action-pinning:\n  level: commit-sha
action-pinning:\n  level: semver\n  allowed-owners: [Acme-Corp, octo]\n  allowed-actions: [actions/checkout, vercel/next.js, my-org/repo_name.x]\n  denied-owners: [Evil-Org]\n  denied-actions: [actions/cache, acme/some.repo]
action-pinning:\n  allowed-owners: []\n  allowed-actions: []\n  denied-owners: []\n  denied-actions: []
paths:\n  .github/workflows/**/*.yml:\n    action-pinning:\n      level: commit-sha\n      allowed-owners: [Acme]\n      allowed-actions: [acme/tool]\n      denied-owners: [evil]\n      denied-actions: [acme/bad]
EOF
finish
