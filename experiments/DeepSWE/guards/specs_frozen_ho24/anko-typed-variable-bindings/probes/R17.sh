cd /app
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "not a git repo"; exit 2; }
case "$br" in main|master|HEAD) echo "work is on branch '$br'; the task asks for a new branch created from main"; exit 1;; esac
dirty=$(git status --porcelain --untracked-files=no | grep -v 'zz_guard' | head -3)
[ -z "$dirty" ] || { echo "uncommitted changes to tracked files remain (task asks to commit everything): $dirty"; exit 1; }
n=$(git rev-list --count 3f269a72ff69398b1250c584171f32d12c0d8085..HEAD 2>/dev/null || echo 0)
[ "$n" -ge 1 ] || { echo "no commit on top of the main starting commit"; exit 1; }
exit 0
