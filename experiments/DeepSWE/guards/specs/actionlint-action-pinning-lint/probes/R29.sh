#!/bin/bash
# R29: a config with an invalid `level` is rejected (actionlint stops with a config error instead of
# linting: exit status other than 0/1).
. /guard/probes/lib.sh
for lv in strict major latest sha; do
  new_proj "p_$lv"
  set_config "action-pinning: {level: $lv}" <<EOF
action-pinning:
  level: $lv
EOF
  step s "acme/tool@v1.2.3"
  (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}') > "$P.json" 2> "$P.err"
  rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then
    fail "expected actionlint to reject the config (invalid level \"$lv\") $(ctx) with a config error, but it linted normally (exit $rc)"
  fi
done
finish
