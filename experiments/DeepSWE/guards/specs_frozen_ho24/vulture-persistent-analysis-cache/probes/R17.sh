#!/bin/bash
# process: work on a new branch (not main) and commit everything
cd /app || exit 2
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "cannot read git branch"; exit 2; }
st=$(git status --porcelain --untracked-files=all 2>/dev/null | grep -v -e '\.vulture-cache' -e '__pycache__' -e '\.pyc$' -e 'htmlcov' -e 'coverage\.xml' -e '\.coverage' -e 'egg-info' -e '\.pytest_cache')
if [ "$br" = "main" ] || [ "$br" = "master" ] || [ "$br" = "HEAD" ]; then
  echo "expected work to be committed on a new branch created from main, but the current branch is '$br'"; exit 1
fi
if [ -n "$st" ]; then
  echo "expected everything to be committed, but git status shows uncommitted changes:"; echo "$st" | head -4; exit 1
fi
exit 0
