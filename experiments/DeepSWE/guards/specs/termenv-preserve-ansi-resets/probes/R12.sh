#!/bin/bash
# "work on this in a new branch from main and commit everything when you are done"
cd /app || exit 2
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'
cur=$(git symbolic-ref --short -q HEAD) || { echo "HEAD is detached; expected work committed on a new branch created from main"; exit 1; }
base=368a3572b8146cc038b3f240da6792003d7e42c5
git cat-file -e "$base^{commit}" 2>/dev/null || { echo "base commit not found"; exit 2; }
bad=0
if [ "$cur" = main ] || [ "$cur" = master ]; then
  echo "still on branch '$cur'; the work should be committed on a new branch created from main"; bad=1
fi
if ! git merge-base --is-ancestor "$base" HEAD; then
  echo "current branch '$cur' is not based on main (base commit $base is not an ancestor of HEAD)"; bad=1
fi
st=$(git status --porcelain | grep -v 'zz_guard_' | head -n 5)
if [ -n "$st" ]; then
  echo "uncommitted changes remain (commit everything):"; echo "$st"; bad=1
fi
if [ "$(git rev-parse HEAD)" = "$base" ]; then echo "no commit has been made on top of main"; bad=1; fi
[ $bad = 0 ] && exit 0
exit 1
