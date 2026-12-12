#!/bin/bash
# Runs the repo's existing test suite; writes IDs of passing tests to $1.
cd /app || exit 2
OUT="$1"
git status --porcelain --untracked-files=all > "$GUARD_TMP/before.txt"
python -m pytest tests -q -p no:cacheprovider -rA -o addopts="" > "$GUARD_TMP/pytest.out" 2>&1
if ! grep -q -E "passed|failed" "$GUARD_TMP/pytest.out"; then tail -20 "$GUARD_TMP/pytest.out"; exit 2; fi
# remove files the test suite created in the repo
git status --porcelain --untracked-files=all | grep '^??' | cut -c4- | while read -r f; do grep -qF "?? $f" "$GUARD_TMP/before.txt" || rm -rf -- "$f"; done
grep -E '^PASSED ' "$GUARD_TMP/pytest.out" | sed 's/^PASSED //' | sort -u > "$OUT"
exit 0
