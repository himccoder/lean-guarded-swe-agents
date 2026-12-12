#!/bin/bash
# R27: everything is committed: HEAD is a new commit on top of the starting commit and the working tree has no
# uncommitted or untracked (non-ignored) files.  Only committed changes are collected (git diff BASE HEAD).
BASE=bc2796e01998ebc2d40818323f93113aed2542ea
G=(git -c safe.directory='*' -C /app)
head=$("${G[@]}" rev-parse HEAD 2>/dev/null)
if [ "$head" = "$BASE" ]; then echo "no commit on top of the starting commit $BASE: the work must be committed"; exit 1; fi
st=$("${G[@]}" status --porcelain --untracked-files=all 2>/dev/null)
if [ -n "$st" ]; then
  echo "uncommitted changes remain ($(printf '%s\n' "$st" | wc -l) paths): $(printf '%s\n' "$st" | head -5 | tr '\n' ';')"; exit 1
fi
exit 0
