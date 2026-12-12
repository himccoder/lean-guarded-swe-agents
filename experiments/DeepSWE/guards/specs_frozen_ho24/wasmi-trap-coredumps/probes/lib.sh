# Shared by the probes: make sure setup built the scenario binary $1 (main|name), else exit 1/2.
need() {
  local st
  st=$(cat "$GUARD_SHARED/$1.status" 2>/dev/null || echo missing)
  case "$st" in
    ok) return 0 ;;
    iface) head -n 4 "$GUARD_SHARED/$1.iface"; exit 1 ;;
    *) echo "guard setup could not build its scenario tests ($1: $st)"; exit 2 ;;
  esac
}
check() {  # $1 = requirement id
  python3 -I "$(dirname "${BASH_SOURCE[0]}")/check.py" "$1" "$GUARD_SHARED/out"
  exit $?
}
