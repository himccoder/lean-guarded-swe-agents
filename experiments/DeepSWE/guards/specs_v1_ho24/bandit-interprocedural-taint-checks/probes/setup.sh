#!/bin/bash
# Build a snapshot of the working tree into $GUARD_SHARED/site so that newly added
# entry points (setup.cfg) are visible without touching the repo or the installed package.
set -e
rm -rf "$GUARD_SHARED/repo" "$GUARD_SHARED/site"
mkdir -p "$GUARD_SHARED/repo"
cp -a /app/. "$GUARD_SHARED/repo/"
rm -rf "$GUARD_SHARED/repo"/*.egg-info "$GUARD_SHARED/repo/build"
cd "$GUARD_SHARED/repo"
git config --global --add safe.directory '*' >/dev/null 2>&1 || true
export PBR_VERSION=1.9.5.dev3
pip install -q --no-build-isolation --no-deps --no-compile --target "$GUARD_SHARED/site" . >"$GUARD_SHARED/setup.log" 2>&1 || { cat "$GUARD_SHARED/setup.log"; exit 1; }
