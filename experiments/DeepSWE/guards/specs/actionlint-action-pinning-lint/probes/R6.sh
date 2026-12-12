#!/bin/bash
# R6: default level is semver (section present without `level`).
. /guard/probes/lib.sh
for variant in empty lists; do
  new_proj "p_$variant"
  if [ "$variant" = empty ]; then
    set_config "action-pinning: {}" <<'EOF'
action-pinning: {}
EOF
  else
    set_config "action-pinning: {allowed-owners: [friend]} (no level)" <<'EOF'
action-pinning:
  allowed-owners: [friend]
EOF
  fi
  step s_mm "acme/tool@v1.2"
  step s_major "acme/tool@v3"
  step s_semver "acme/tool@v1.2.3"
  step s_pre "acme/tool@v1.2.3-rc.1"
  reuse r_mm "acme/wf/.github/workflows/ci.yml@v1.2"
  lint
  expect_flag s_mm "default level semver: vMAJOR.MINOR is not enough"
  expect_flag s_major "default level semver"
  expect_clean s_semver "default level semver is satisfied"
  expect_clean s_pre "default level semver is satisfied"
  expect_flag r_mm "default level semver: vMAJOR.MINOR is not enough"
done
finish
