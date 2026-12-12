#!/usr/bin/env bash
# One-time setup: run every vitest probe test once (core + prompts) and keep the JSON reports in
# $GUARD_SHARED, so each R*.sh only reads its result. If a report is missing, probes run their own tests.
set -u
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
: "${GUARD_SHARED:?GUARD_SHARED not set}"
mkdir -p "$GUARD_SHARED"
for pkg in core prompts; do
	dest="test/zz_guard_setup_${pkg}_probe.test.ts"
	GUARD_CLEAN+=("$APP/packages/$pkg/$dest")
	rm -f "$GUARD_SHARED/$pkg.json"
	cp "$PROBES_DIR/$pkg.probe.ts" "$APP/packages/$pkg/$dest"
	VT_TIMEOUT=400 vt_run "$pkg" "$dest" "$GUARD_SHARED/$pkg.json"
	echo "$pkg probe suite: vitest rc=$?"
	rm -f "$APP/packages/$pkg/$dest"
done
exit 0
