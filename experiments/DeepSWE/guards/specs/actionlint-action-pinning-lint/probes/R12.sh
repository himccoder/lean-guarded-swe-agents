#!/bin/bash
# R12: docker:// refs are skipped, at every level.
. /guard/probes/lib.sh
for level in commit-sha semver major-minor; do
  new_proj "p_$level"
  set_config "action-pinning: {level: $level}" <<EOF
action-pinning:
  level: $level
EOF
  step s_tag "docker://alpine:3.18"
  step s_notag "docker://alpine"
  step s_latest "docker://ghcr.io/acme/image:latest"
  step control "acme/tool@main"
  lint
  expect_flag control "control: a mutable remote ref must be flagged"
  expect_clean s_tag "docker ref must be skipped"
  expect_clean s_notag "docker ref must be skipped"
  expect_clean s_latest "docker ref must be skipped"
done
finish
