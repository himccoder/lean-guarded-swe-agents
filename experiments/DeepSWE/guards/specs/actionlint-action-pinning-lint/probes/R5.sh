#!/bin/bash
# R5: level commit-sha requires a full 40-character lowercase hex SHA.
. /guard/probes/lib.sh
new_proj p
set_config "action-pinning: {level: commit-sha}" <<'EOF'
action-pinning:
  level: commit-sha
EOF
UPPER=$(echo "$SHA40" | tr 'a-f' 'A-F')
step s_sha "acme/tool@$SHA40"
step s_upper "acme/tool@$UPPER"
step s_short "acme/tool@${SHA40:0:7}"
step s_39 "acme/tool@${SHA40:0:39}"
step s_41 "acme/tool@${SHA40}a"
step s_semver "acme/tool@v1.2.3"
step s_main "acme/tool@main"
reuse r_sha "acme/wf/.github/workflows/ci.yml@$SHA40"
reuse r_semver "acme/wf/.github/workflows/ci.yml@v1.2.3"
lint
expect_clean s_sha "full 40-char lowercase hex SHA"
expect_flag s_upper "uppercase hex is not a lowercase SHA"
expect_flag s_short "7-char short SHA"
expect_flag s_39 "39 hex chars"
expect_flag s_41 "41 hex chars"
expect_flag s_semver "semver tag is not a commit SHA"
expect_flag s_main "branch"
expect_clean r_sha "full 40-char lowercase hex SHA"
expect_flag r_semver "semver tag is not a commit SHA"
finish
