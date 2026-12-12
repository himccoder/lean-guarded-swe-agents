#!/bin/bash
# R9 (preserve): without an action-pinning section (no config file, or a config with only other
# sections) the rule is disabled and these workflows lint clean (exit 0), exactly as before.
. /guard/probes/lib.sh
for variant in noconfig otherconfig; do
  new_proj "p_$variant"
  if [ "$variant" = otherconfig ]; then
    set_config "self-hosted-runner/config-variables/paths only" <<'EOF'
self-hosted-runner:
  labels: [my-runner]
config-variables: null
paths:
  .github/workflows/**/*.yml:
    ignore: ['some unrelated message']
EOF
  fi
  step s_main "acme/tool@main"
  step s_co "actions/checkout@v4"
  reuse r_main "acme/wf/.github/workflows/ci.yml@main"
  lint
  if [ "$LINT_OK" -eq 1 ]; then
    expect_clean s_main; expect_clean s_co; expect_clean r_main
    if [ "$AL_RC" -ne 0 ]; then
      fail "expected exit 0 and no errors (as before the change) $(ctx); got exit $AL_RC with: $(head -2 "$P.tsv" | cut -f1,3,4 | tr '\t\n' ' |')"
    fi
  fi
done
finish
