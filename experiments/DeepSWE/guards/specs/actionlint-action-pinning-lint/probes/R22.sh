#!/bin/bash
# R22 (ambiguous, recommended reading): for an action whose owner/repo appears in the known popular-actions
# data, the action-pinning error message mentions the version known for it
# (SamKirkland/FTP-Deploy-Action -> v4.3.6, softprops/action-gh-release -> v2).
. /guard/probes/lib.sh
for cfg in "{}" "{level: commit-sha}" "{level: major-minor}"; do
  new_proj p
  set_config "action-pinning: $cfg" <<EOF
action-pinning: $cfg
EOF
  step ftp "SamKirkland/FTP-Deploy-Action@main"
  step rel "softprops/action-gh-release@main"
  lint
  [ "$LINT_OK" -eq 1 ] || continue
  m=$(pin_msgs ftp)
  if [ -z "$m" ]; then
    fail "expected an action-pinning error for $(desc_of ftp) $(ctx), but none was reported"
  elif ! printf '%s' "$m" | grep -qF 'v4.3.6'; then
    fail "error for known popular action SamKirkland/FTP-Deploy-Action (known version v4.3.6 in popular-actions data) should suggest that version $(ctx); got: $(echo "$m" | head -1)"
  fi
  m=$(pin_msgs rel)
  if [ -z "$m" ]; then
    fail "expected an action-pinning error for $(desc_of rel) $(ctx), but none was reported"
  elif ! printf '%s' "$m" | grep -qE 'v2([^0-9]|$)'; then
    fail "error for known popular action softprops/action-gh-release (known version v2 in popular-actions data) should suggest that version $(ctx); got: $(echo "$m" | head -1)"
  fi
done
finish
