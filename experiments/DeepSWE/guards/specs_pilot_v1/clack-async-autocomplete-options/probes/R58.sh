#!/usr/bin/env bash
# @clack/core must still build with the repo's build (unbuild; root "pretest" builds before tests, and
# @clack/prompts resolves @clack/core through packages/core/dist). Built in a copy under $GUARD_TMP so the
# repo (incl. an existing dist/) is untouched; the built module must export AutocompletePrompt.
source "$(dirname "$0")/lib.sh"
T="$GUARD_TMP/buildrepo"
mkdir -p "$T/packages/core" || exit 2
cp "$APP/package.json" "$APP/tsconfig.json" "$APP/build.preset.ts" "$T/" || { echo "cannot copy build config"; exit 2; }
ln -s "$APP/node_modules" "$T/node_modules"
(cd "$APP/packages/core" && tar --exclude=./node_modules --exclude=./dist -cf - .) | (cd "$T/packages/core" && tar xf -) || exit 2
ln -s "$APP/packages/core/node_modules" "$T/packages/core/node_modules"
[ -x "$APP/node_modules/.bin/unbuild" ] || { echo "unbuild not available"; exit 2; }
(cd "$T/packages/core" && timeout 240 "$APP/node_modules/.bin/unbuild") >"$GUARD_TMP/build.log" 2>&1
rc=$?
[ $rc -eq 124 ] && { echo "core build timed out"; exit 2; }
if [ $rc -ne 0 ]; then
	echo "pnpm --filter @clack/core build (unbuild) fails, exit $rc:"
	grep -v '^\s*$' "$GUARD_TMP/build.log" | grep -i -E 'error|fail|warn' | head -4 | cut -c1-300
	exit 1
fi
node --input-type=module -e "
const m = await import('$T/packages/core/dist/index.mjs');
if (typeof m.AutocompletePrompt !== 'function') { console.log('built @clack/core does not export AutocompletePrompt'); process.exit(1); }
" || exit 1
exit 0
