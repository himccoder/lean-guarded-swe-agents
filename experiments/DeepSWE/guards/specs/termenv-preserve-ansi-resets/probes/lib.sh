# usage: source /guard/probes/lib.sh; run_go R3
# Builds /guard/probes/go/$1.go (package main) together with emu.go inside a temp dir of the repo,
# runs it, and maps the exit codes. Build failure: exit 1 for R0, else exit 2 (no information).
run_go() {
  local id="$1"; local dir="/app/zz_guard_${id}_x"
  trap 'rm -rf "$dir"' EXIT
  mkdir -p "$dir" && cp /guard/probes/go/emu.go.txt "$dir/emu.go" && cp "/guard/probes/go/$id.go.txt" "$dir/main.go" || exit 2
  mkdir -p "${GUARD_TMP:-/tmp}"
  if ! (cd /app && go build -o "${GUARD_TMP:-/tmp}/$id.bin" "./zz_guard_${id}_x") >"${GUARD_TMP:-/tmp}/build.log" 2>&1; then
    if [ "$id" = R0 ]; then
      echo "R0: the new API does not build:"; head -n 4 "${GUARD_TMP:-/tmp}/build.log" | cut -c1-220; exit 1
    fi
    echo "probe $id could not build its scenario (missing or different API?):"; head -n 3 "${GUARD_TMP:-/tmp}/build.log" | cut -c1-200; exit 2
  fi
  rm -rf "$dir"
  "${GUARD_TMP:-/tmp}/$id.bin"
  exit $?
}
