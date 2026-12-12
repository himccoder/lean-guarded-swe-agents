#!/bin/bash
source /guard/probes/lib.sh
# process: work on a new branch (not the starting default branch) and commit everything
cd /app
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
if [ "$br" = main ] || [ "$br" = master ] || [ "$br" = HEAD ]; then echo "work is on branch '$br'; expected a new branch created from main"; exit 1; fi
n=$(git rev-list --count 1ac64ef1a57a531c2723c59848890b88e816d777..HEAD 2>/dev/null) || exit 2
[ "$n" -ge 1 ] || { echo "branch '$br' has no commits beyond the base commit"; exit 1; }
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then echo "uncommitted changes to tracked files remain:"; git status --porcelain --untracked-files=no | head -5; exit 1; fi
if [ -n "$(git ls-files --others --exclude-standard | grep -Ev '^(opa|zz_guard)' | grep -E '\.(go|rego|md|json)$' | head -1)" ]; then echo "untracked source files not committed:"; git ls-files --others --exclude-standard | grep -E '\.(go|rego|md|json)$' | head -5; exit 1; fi
exit 0
