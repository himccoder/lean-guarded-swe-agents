#!/bin/bash
# R31: malformed owner/repo entries are rejected, in allowed-actions and in denied-actions.
. /guard/probes/lib.sh
for key in allowed-actions denied-actions; do
  for bad in acme "acme/" "/tool"; do
    new_proj p
    set_config "action-pinning: {$key: [\"$bad\"]}" <<EOF
action-pinning:
  $key: ["$bad"]
EOF
    step s "acme/tool@v1.2.3"
    (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}') > "$P.json" 2> "$P.err"
    rc=$?
    if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then
      fail "expected actionlint to reject the config (malformed owner/repo \"$bad\" in $key) $(ctx) with a config error, but it linted normally (exit $rc)"
    fi
  done
done
finish
