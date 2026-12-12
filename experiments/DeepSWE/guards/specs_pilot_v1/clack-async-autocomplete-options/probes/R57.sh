#!/usr/bin/env bash
# Existing behaviour for static / synchronous options: the base commit's own autocomplete tests (core, prompts
# wrappers incl. snapshots) and path tests (path() uses a synchronous options function) must still pass.
# The base versions are taken from git, so edits to the in-repo copies cannot mask a behaviour change.
source "$(dirname "$0")/lib.sh"
failed=()
run_base() { # pkg, base path, in-repo dest (rel to packages/pkg), [snapshot base path]
	local pkg=$1 src=$2 rel=$3 snap=${4:-}
	local dest="$APP/packages/$pkg/$rel"
	GUARD_CLEAN+=("$dest")
	git -C "$APP" show "$BASE_COMMIT:$src" >"$dest" 2>/dev/null || { echo "cannot read $src at base commit"; exit 2; }
	if [ -n "$snap" ]; then
		local sdest
		sdest="$(dirname "$dest")/__snapshots__/$(basename "$dest").snap"
		GUARD_CLEAN+=("$sdest")
		git -C "$APP" show "$BASE_COMMIT:$snap" >"$sdest" 2>/dev/null || { echo "cannot read $snap at base commit"; exit 2; }
	fi
}
run_base core packages/core/test/prompts/autocomplete.test.ts test/prompts/zz_guard_R57_autocomplete.test.ts
run_base prompts packages/prompts/test/autocomplete.test.ts test/zz_guard_R57_autocomplete.test.ts \
	packages/prompts/test/__snapshots__/autocomplete.test.ts.snap
run_base prompts packages/prompts/test/path.test.ts test/zz_guard_R57_path.test.ts \
	packages/prompts/test/__snapshots__/path.test.ts.snap

for pkg in core prompts; do
	out="$GUARD_TMP/R57-$pkg.json"
	vt_run "$pkg" zz_guard_R57_ "$out"
	rc=$?
	[ $rc -eq 124 ] && { echo "base autocomplete tests ($pkg) timed out"; exit 2; }
	[ -s "$out" ] || { echo "vitest produced no report for $pkg (rc=$rc): $(tail -3 "$out.log" | tr '\n' ' ' | cut -c1-300)"; exit 2; }
	node -e '
const d = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
let n = 0;
for (const f of d.testResults) {
  const file = f.name.split("/").pop().replace("zz_guard_R57_", "");
  if (!(f.assertionResults || []).length && f.status === "failed") console.log(`${file}: failed to load: ${String(f.message).split("\n")[0].slice(0, 200)}`);
  for (const a of f.assertionResults || []) { n++; if (a.status !== "passed") console.log(`${file} > ${[...a.ancestorTitles, a.title].join(" > ")}: ${String((a.failureMessages || [])[0] || "").replace(/\x1b\[[0-9;]*m/g, "").split("\n")[0].slice(0, 160)}`); }
}
if (n === 0) console.log("NO_TESTS");
' "$out" >"$GUARD_TMP/R57-$pkg.txt"
	if grep -q NO_TESTS "$GUARD_TMP/R57-$pkg.txt"; then echo "no base tests ran for $pkg"; exit 2; fi
	while IFS= read -r l; do [ -n "$l" ] && failed+=("$l"); done <"$GUARD_TMP/R57-$pkg.txt"
done
if [ ${#failed[@]} -gt 0 ]; then
	echo "base-commit autocomplete/path tests (static & sync options) now fail: ${#failed[@]} test(s); e.g."
	printf '%s\n' "${failed[@]:0:4}"
	exit 1
fi
exit 0
