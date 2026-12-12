# usage: guard_run <pkg dir> <pkg name> <template: http|blob> <TestName regex> [r0]
# Copies the guard test files into the package, runs them, maps the outcome to exit codes, removes them.
G=/guard/probes/lib
guard_run() {
  local dir=$1 pkg=$2 tpl=$3 tn=$4 r0=${5:-}
  local key=uploads pub=upload
  [ "$pkg" = artifactory ] && key=artifactories && pub=artifactory
  local f1=$dir/zz_guard_lib_test.go f2=$dir/zz_guard_${tpl}_test.go
  sed "s/PKGNAME/$pkg/" $G/guardlib.go.txt > $f1
  sed "s/__PKG__/$pkg/g; s/__KEY__/$key/g; s/__PUBLISHER__/$pub/g" $G/${tpl}_test.go.txt > $f2
  local out; out=$(mktemp)
  ( cd /app && GUARD_R0=$r0 go test -count=1 -timeout 240s -run "$tn" ./$dir/ >$out 2>&1 ); local rc=$?
  rm -f $f1 $f2; rm -rf /app/$dir/zz_guard_data_*
  if [ $rc -eq 0 ]; then rm -f $out; return 0; fi
  if grep -q "GUARD_VIOLATION" $out; then grep -h "GUARD_VIOLATION" $out | head -4 | sed 's/^ *GUARD_VIOLATION: //'; rm -f $out; return 1; fi
  if grep -q "GUARD_NOINFO" $out; then grep -h "GUARD_NOINFO" $out | head -3; rm -f $out; return 2; fi
  if grep -qE "build failed|\[setup failed\]|cannot find package|undefined:|cannot use|too many errors" $out; then
    echo "build/compile problem while running the probe (pkg $pkg):"; head -8 $out
    if [ "$r0" = 1 ]; then return 1; fi
    return 2
  fi
  echo "probe test failed unexpectedly (pkg $pkg):"; grep -vE "^(FAIL|---|ok )" $out | head -6
  return 2
}

# R0 helper: run TestGuard_R0 of upload and blob in ONE go test invocation (one build, faster under emulation).
guard_run_r0() {
  local u=internal/pipe/upload b=internal/pipe/blob
  sed "s/PKGNAME/upload/" $G/guardlib.go.txt > $u/zz_guard_lib_test.go
  sed "s/PKGNAME/blob/" $G/guardlib.go.txt > $b/zz_guard_lib_test.go
  sed "s/__PKG__/upload/g; s/__KEY__/uploads/g; s/__PUBLISHER__/upload/g" $G/http_test.go.txt > $u/zz_guard_http_test.go
  cp $G/blob_test.go.txt $b/zz_guard_blob_test.go
  local out; out=$(mktemp)
  ( cd /app && GUARD_R0=1 go test -count=1 -timeout 280s -run 'TestGuard_R0$' ./$u/ ./$b/ >$out 2>&1 ); local rc=$?
  rm -f $u/zz_guard_*_test.go $b/zz_guard_*_test.go
  if [ $rc -eq 0 ]; then rm -f $out; return 0; fi
  if grep -q "GUARD_VIOLATION" $out; then grep -h "GUARD_VIOLATION" $out | head -4 | sed 's/^ *GUARD_VIOLATION: //'; return 1; fi
  echo "build/test problem while running the smoke probe:"; grep -vE "^(FAIL|---|ok )" $out | head -8
  return 1
}
