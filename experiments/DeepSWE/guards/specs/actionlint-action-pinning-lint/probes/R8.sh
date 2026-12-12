#!/bin/bash
# R8 (preserve): `action-pinning: null` keeps the rule disabled. These workflows lint clean on the
# starting repo (exit 0, no errors at all); that must stay so.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: null" <<'EOF'
action-pinning: null
EOF
step s_main "acme/tool@main"
step s_co "actions/checkout@v4"
step s_major "acme/tool@v1"
reuse r_main "acme/wf/.github/workflows/ci.yml@main"
lint
if [ "$LINT_OK" -eq 1 ]; then
  expect_clean s_main; expect_clean s_co; expect_clean s_major; expect_clean r_main
  if [ "$AL_RC" -ne 0 ]; then
    fail "expected exit 0 and no errors (as before the change) $(ctx); got exit $AL_RC with: $(head -2 "$P.tsv" | cut -f1,3,4 | tr '\t\n' ' |')"
  fi
fi
finish
