#!/usr/bin/env bash
# "commit everything when you are done": at least one commit on top of main and a clean working tree
# (no modified/staged tracked files, no untracked non-ignored files). Guard probe files are ignored.
source "$(dirname "$0")/lib.sh"
head=$(git -C "$APP" rev-parse HEAD 2>/dev/null) || { echo "not a git repository"; exit 2; }
if [ "$head" = "$BASE_COMMIT" ]; then
	echo "nothing committed: HEAD is still main's base commit ${BASE_COMMIT:0:7}; commit the work"
	exit 1
fi
dirty=$(git -C "$APP" status --porcelain --untracked-files=all 2>/dev/null | grep -v 'zz_guard_')
if [ -n "$dirty" ]; then
	echo "uncommitted changes left in the working tree ($(echo "$dirty" | wc -l) path(s)); commit everything, e.g.:"
	echo "$dirty" | head -4
	exit 1
fi
exit 0
