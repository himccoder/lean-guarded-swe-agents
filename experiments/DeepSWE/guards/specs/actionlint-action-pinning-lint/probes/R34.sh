#!/bin/bash
# R34 (implied): an invalid -action-pinning-level value is rejected (exit status other than 0/1), while
# valid values are accepted.
. /guard/probes/lib.sh
new_proj p
step s "acme/tool@v1.2.3"
for lv in major-minor semver commit-sha; do
  lint -action-pinning-level "$lv"
done
for lv in bogus strict; do
  (cd "$P" && "$AL" -no-color -shellcheck= -pyflakes= -format '{{json .}}' -action-pinning-level "$lv") > "$P.json" 2> "$P.err"
  rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then
    fail "expected actionlint -action-pinning-level $lv to be rejected (invalid level), but it linted normally (exit $rc)"
  fi
done
finish
