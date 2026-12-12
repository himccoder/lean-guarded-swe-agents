#!/bin/bash
# R23: a per-path `action-pinning` entry overrides the pinning level for matching files only
# (stricter and less strict overrides).
. /guard/probes/lib.sh
new_proj p
set_config "global level semver; paths strict_*.yml: {level: commit-sha}; paths lenient_*.yml: {level: major-minor}" <<'EOF'
action-pinning:
  level: semver
paths:
  .github/workflows/strict_*.yml:
    action-pinning:
      level: commit-sha
  .github/workflows/lenient_*.yml:
    action-pinning:
      level: major-minor
EOF
step strict_semver "acme/tool@v1.2.3"
step strict_sha "acme/tool@$SHA40"
reuse strict_reuse "acme/wf/.github/workflows/ci.yml@v1.2.3"
step lenient_mm "acme/tool@v1.2"
step lenient_major "acme/tool@v1"
reuse lenient_reuse "acme/wf/.github/workflows/ci.yml@v1.2"
step other_semver "acme/tool@v1.2.3"
step other_mm "acme/tool@v1.2"
lint
expect_flag strict_semver "per-path level commit-sha"
expect_clean strict_sha "per-path level commit-sha satisfied"
expect_flag strict_reuse "per-path level commit-sha"
expect_clean lenient_mm "per-path level major-minor satisfied"
expect_flag lenient_major "per-path level major-minor"
expect_clean lenient_reuse "per-path level major-minor satisfied"
expect_clean other_semver "global level semver satisfied"
expect_flag other_mm "global level semver applies to non-matching file"
finish
