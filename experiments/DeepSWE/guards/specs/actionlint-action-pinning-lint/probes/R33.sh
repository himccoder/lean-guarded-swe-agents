#!/bin/bash
# R33 (implied): validation also applies inside per-path action-pinning sections.
. /guard/probes/lib.sh
while IFS='|' read -r what body; do
  new_proj p
  printf 'paths:\n  .github/workflows/*.yml:\n    action-pinning:\n      %s\n' "$body" > "$P/.github/actionlint.yaml"
  CFG_DESC="paths: .github/workflows/*.yml: {action-pinning: {$body}}"
  step s "acme/tool@v1.2.3"
  (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}') > "$P.json" 2> "$P.err"
  rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then
    fail "expected actionlint to reject the config ($what in a per-path section) $(ctx) with a config error, but it linted normally (exit $rc)"
  fi
done <<'EOF'
invalid level|level: bogus
owner with a slash|allowed-owners: [acme/tool]
owner with a slash|denied-owners: [acme/tool]
malformed owner/repo|allowed-actions: [acme]
malformed owner/repo|denied-actions: [acme]
EOF
finish
