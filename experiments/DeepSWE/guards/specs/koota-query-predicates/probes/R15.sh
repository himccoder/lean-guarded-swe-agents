cd /app || exit 2
BASE=9c434858b2b522002f8c5eb4a554fa8836a7cf3c
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
st=$(git status --porcelain 2>/dev/null | grep -v 'zz_guard_' | head -5)
ahead=$(git rev-list --count "$BASE..HEAD" 2>/dev/null || echo 0)
msg=""
case "$br" in main|master|HEAD) msg="work is on '$br' (expected a new branch created from main). ";; esac
[ "$ahead" -gt 0 ] || msg="${msg}no commit beyond the base commit exists on this branch. "
[ -z "$st" ] || msg="${msg}uncommitted changes remain (git status --porcelain): $(echo "$st" | tr '\n' ';'). "
if [ -n "$msg" ]; then echo "$msg"; echo "Expected: a new branch from main with all changes committed."; exit 1; fi
exit 0
