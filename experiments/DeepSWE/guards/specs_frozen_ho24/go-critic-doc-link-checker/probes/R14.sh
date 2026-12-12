#!/bin/bash
# existing DocCommentVisitor user (deprecatedComment) must keep working
source /guard/probes/lib.sh
[ -x "$GUARD_SHARED/gc" ] || { echo "go-critic CLI failed to build"; exit 1; }
mkdir -p "$GUARD_TMP/dep" && cd "$GUARD_TMP/dep"
printf 'module dep\n\ngo 1.24\n' > go.mod
cat > a.go <<'EOT'
package dep

// Foo does things.
// Deprecated: use Bar.
func Foo() {}
EOT
"$GUARD_SHARED/gc" check -enable deprecatedComment ./... > out.txt 2>&1
if grep -q 'deprecatedComment' out.txt; then exit 0; fi
echo "go-critic check -enable deprecatedComment no longer reports 'Deprecated:' not at paragraph start (expected a deprecatedComment warning, got: $(head -c 200 out.txt | head -2))"
exit 1
