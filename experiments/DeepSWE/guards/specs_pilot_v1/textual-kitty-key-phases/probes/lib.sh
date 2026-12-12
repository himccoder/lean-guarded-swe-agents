# Shared runner for the textual-kitty-key-phases probes (sourced by R*.sh).
GUARD_PROBES="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
run_py() {  # run_py <script.py> <timeout_seconds>
  cd /app || { echo "cannot cd to /app"; exit 2; }
  timeout "$2" python "$GUARD_PROBES/$1"
  local rc=$?
  if [ "$rc" -eq 124 ]; then echo "probe $1 timed out after $2 s"; exit 2; fi
  if [ "$rc" -gt 2 ]; then echo "probe $1 crashed (exit $rc)"; exit 2; fi
  exit "$rc"
}
