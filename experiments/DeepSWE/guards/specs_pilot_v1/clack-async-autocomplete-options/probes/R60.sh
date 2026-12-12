#!/usr/bin/env bash
# Work happens on a new branch created from main (the base commit), not on main itself.
source "$(dirname "$0")/lib.sh"
b=$(git -C "$APP" rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "not a git repository"; exit 2; }
if [ "$b" = main ] || [ "$b" = master ] || [ "$b" = HEAD ]; then
	echo "expected the work on a new branch created from main; HEAD is '$b'"
	exit 1
fi
if ! git -C "$APP" merge-base --is-ancestor "$BASE_COMMIT" HEAD 2>/dev/null; then
	echo "branch '$b' does not start from main: base commit ${BASE_COMMIT:0:7} is not an ancestor of HEAD"
	exit 1
fi
exit 0
