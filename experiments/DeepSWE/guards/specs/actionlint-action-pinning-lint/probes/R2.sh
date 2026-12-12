#!/bin/bash
# R2: job-level reusable workflow `uses:` references are checked too.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {}" <<'EOF'
action-pinning: {}
EOF
reuse rw_main "acme/workflows/.github/workflows/ci.yml@main"
reuse rw_major "acme/workflows/.github/workflows/ci.yml@v1"
reuse rw_semver "acme/workflows/.github/workflows/ci.yml@v1.2.3"
reuse rw_sha "acme/workflows/.github/workflows/ci.yml@$SHA40"
lint
expect_flag rw_main "mutable branch ref"
expect_flag rw_major "default level semver needs vMAJOR.MINOR.PATCH"
expect_clean rw_semver "pinned to semver"
expect_clean rw_sha "pinned to a full commit SHA"
finish
