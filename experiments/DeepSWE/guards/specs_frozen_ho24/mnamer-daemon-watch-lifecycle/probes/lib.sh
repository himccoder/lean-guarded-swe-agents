# shared helpers; source with: . /guard/probes/lib.sh
export PYTHONPATH=/app${PYTHONPATH:+:$PYTHONPATH}
export PYTHONDONTWRITEBYTECODE=1
W="${GUARD_TMP:-/tmp/guard_w}/w.$$"
mkdir -p "$W"
LASTOUT=""; LASTRC=0
# mn ARGS... : run mnamer from /app with a 120s limit, capture stdout+stderr into LASTOUT, rc into LASTRC
mn() {
  LASTOUT=$(cd /app && timeout 120 python -m mnamer "$@" 2>&1 </dev/null); LASTRC=$?
  LASTOUT=$(printf '%s' "$LASTOUT" | sed $'s/\x1b\\[[0-9;]*m//g')
}
fail() { printf '%s\n' "$@" | head -5; exit 1; }
cleanup_daemons() {
  # stop any daemon we started, then kill leftovers whose command line mentions our scratch dir
  for s in "$W"/*state*.json; do [ -e "$s" ] && (cd /app && timeout 60 python -m mnamer --daemon stop --daemon-state "$s" >/dev/null 2>&1 </dev/null); done
  pkill -f "$W" >/dev/null 2>&1 || true
}
trap 'cleanup_daemons' EXIT
# a sanity check that mnamer runs at all; exit 2 (cannot evaluate) otherwise
mn --version
case "$LASTOUT" in *"mnamer version"*) ;; *) echo "probe cannot run mnamer: $LASTOUT"; exit 2;; esac
