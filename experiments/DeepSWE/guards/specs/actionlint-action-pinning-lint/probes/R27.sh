#!/bin/bash
# R27 (ambiguous, recommended reading): the CLI level also wins over per-path level overrides.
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
step lenient_mm "acme/tool@v1.2"
lint -action-pinning-level semver
expect_clean strict_semver "CLI level semver overrides the per-path level commit-sha"
expect_flag lenient_mm "CLI level semver overrides the per-path level major-minor"
finish
