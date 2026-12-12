#!/bin/bash
# R21: denied entries are only subject to pinning checks, not blocked: properly pinned refs pass.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {allowed-owners: [acme], denied-actions: [acme/risky], denied-owners: [evil]}" <<'EOF'
action-pinning:
  allowed-owners: [acme]
  denied-actions: [acme/risky, some/thing]
  denied-owners: [evil]
EOF
step control "acme/risky@main"
step s_risky_semver "acme/risky@v1.2.3"
step s_risky_sha "acme/risky@$SHA40"
step s_evil_semver "evil/x@v2.0.0"
step s_thing "some/thing@v1.0.0-rc.1"
reuse r_evil "evil/wf/.github/workflows/ci.yml@v1.2.3"
lint
expect_flag control "control: denied action with a branch ref must be flagged"
expect_clean s_risky_semver "denied but pinned to semver"
expect_clean s_risky_sha "denied but pinned to a SHA"
expect_clean s_evil_semver "denied owner but pinned to semver"
expect_clean s_thing "denied but pinned to semver"
expect_clean r_evil "denied owner but pinned to semver"
new_proj p2
set_config "action-pinning: {level: commit-sha, denied-actions: [acme/risky], denied-owners: [evil]}" <<'EOF'
action-pinning:
  level: commit-sha
  denied-actions: [acme/risky]
  denied-owners: [evil]
EOF
step s_risky_sha "acme/risky@$SHA40"
step s_evil_sha "evil/x@$SHA40"
lint
expect_clean s_risky_sha "denied but pinned to a SHA"
expect_clean s_evil_sha "denied owner but pinned to a SHA"
finish
