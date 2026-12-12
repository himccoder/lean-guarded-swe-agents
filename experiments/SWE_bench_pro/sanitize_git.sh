# Remove every git object not reachable from the base commit (V1 images ship a full upstream
# clone, so the fixing commit and later history are otherwise one `git log master` away).
# usage (inside the agent container): bash sanitize_git.sh <repo_dir> <base_commit>
set -e
cd "$1"; B="$2"
git config --global --add safe.directory "$1"
git reset -q --hard "$B"; git checkout -q --detach "$B"
git remote | xargs -r -n1 git remote remove
git tag -l | xargs -r git tag -d >/dev/null
git for-each-ref --format='%(refname)' | while read -r r; do git update-ref -d "$r" 2>/dev/null || true; done
git checkout -q -B master "$B"
git stash clear 2>/dev/null || true
rm -f .git/FETCH_HEAD .git/ORIG_HEAD .git/shallow
git reflog expire --expire=now --all
git gc -q --prune=now
