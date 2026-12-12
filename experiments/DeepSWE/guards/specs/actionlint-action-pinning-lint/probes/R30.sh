#!/bin/bash
# R30: owners containing a slash are rejected, in allowed-owners and in denied-owners.
. /guard/probes/lib.sh
for key in allowed-owners denied-owners; do
  new_proj "p_$key"
  set_config "action-pinning: {$key: [acme/tool]}" <<EOF
action-pinning:
  $key: [acme/tool]
EOF
  step s "acme/tool@v1.2.3"
  (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}') > "$P.json" 2> "$P.err"
  rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then
    fail "expected actionlint to reject the config (owner with a slash in $key) $(ctx) with a config error, but it linted normally (exit $rc)"
  fi
done
finish
