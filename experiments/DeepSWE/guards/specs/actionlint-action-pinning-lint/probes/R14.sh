#!/bin/bash
# R14: a static action name with a dynamic-expression ref is flagged with an error saying the ref is a
# dynamic expression that cannot be verified, at every level.
. /guard/probes/lib.sh
for cfg in "{}" "{level: major-minor}" "{level: semver}" "{level: commit-sha}"; do
  new_proj p
  set_config "action-pinning: $cfg" <<EOF
action-pinning: $cfg
EOF
  step s_dyn "acme/tool@\${{ matrix.ref }}"
  step s_dyn2 "actions/checkout@\${{ github.sha }}"
  lint
  [ "$LINT_OK" -eq 1 ] || continue
  for n in s_dyn s_dyn2; do
    m=$(pin_msgs "$n")
    if [ -z "$m" ]; then
      fail "expected an action-pinning error for $(desc_of "$n") $(ctx) (ref is a dynamic expression), but none was reported"
    elif ! printf '%s' "$m" | grep -qiE 'dynamic|expression'; then
      fail "action-pinning error for $(desc_of "$n") $(ctx) should say the ref is a dynamic expression that cannot be verified; got: $(echo "$m" | head -1)"
    fi
  done
done
finish
