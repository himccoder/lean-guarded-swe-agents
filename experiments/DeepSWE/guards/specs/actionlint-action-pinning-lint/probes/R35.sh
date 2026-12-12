#!/bin/bash
# R35: messages distinguish reusable workflow calls from step actions. With the ref text removed, the
# reusable-workflow message must mention a workflow, the step message must not call it a reusable workflow,
# and the two messages must differ.
. /guard/probes/lib.sh
for cfg in "{}" "{level: major-minor}" "{level: commit-sha}"; do
  new_proj p
  set_config "action-pinning: $cfg" <<EOF
action-pinning: $cfg
EOF
  SSPEC="acme/tool@main"; RSPEC="acme/tool/.github/workflows/build.yml@main"
  step st "$SSPEC"
  reuse rw "$RSPEC"
  lint
  [ "$LINT_OK" -eq 1 ] || continue
  ms=$(pin_msgs st | head -1); mr=$(pin_msgs rw | head -1)
  if [ -z "$ms" ] || [ -z "$mr" ]; then
    fail "expected action-pinning errors for both $(desc_of st) and $(desc_of rw) $(ctx); got step: '${ms}' reusable: '${mr}'"
    continue
  fi
  strip() { printf '%s' "$1" | awk -v a="$RSPEC" -v b="$SSPEC" '{ while ((i = index($0, a)) > 0) $0 = substr($0, 1, i - 1) substr($0, i + length(a)); while ((i = index($0, b)) > 0) $0 = substr($0, 1, i - 1) substr($0, i + length(b)); gsub(/\.github\/workflows/, ""); print }'; }
  ns=$(strip "$ms"); nr=$(strip "$mr")
  if ! printf '%s' "$nr" | grep -qi 'workflow'; then
    fail "message for $(desc_of rw) $(ctx) should identify it as a reusable workflow (the word 'workflow' outside the ref); got: $mr"
  elif printf '%s' "$ns" | grep -qi 'reusable workflow'; then
    fail "message for $(desc_of st) $(ctx) calls the step action a reusable workflow; got: $ms"
  elif [ "$ns" = "$nr" ]; then
    fail "messages for a step action and a reusable workflow call are identical apart from the ref $(ctx): $ms"
  fi
done
finish
