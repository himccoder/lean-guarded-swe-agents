#!/usr/bin/env bash
# The public TypeScript types accept the new interface: an async (search, { signal }) options resolver and
# every async option named by the task, on AutocompletePrompt and on both wrappers, and expose the new
# members (loading, loadError, searchTooShort, retryCount, clearCache()). Only errors located in the probe
# file count; errors elsewhere in the repo are not this requirement's business.
source "$(dirname "$0")/lib.sh"
F="$APP/zz_guard_R59_types.ts"
C="$APP/zz_guard_R59_tsconfig.json"
GUARD_CLEAN+=("$F" "$C")
cat >"$F" <<'EOF'
import { AutocompletePrompt } from './packages/core/src/index.js';
import { autocomplete, autocompleteMultiselect } from './packages/prompts/src/index.js';

type Opt = { value: string; label?: string };
const resolver = async (search: string, { signal }: { signal: AbortSignal }): Promise<Opt[]> => {
	void signal;
	return [{ value: search }];
};
const zeroArg = async (): Promise<Opt[]> => [{ value: 'a' }];
const asyncOpts = {
	debounceMs: 150,
	cacheResults: true,
	maxCacheSize: 10,
	minSearchLength: 2,
	maxRetries: 2,
	retryDelay: 100,
	retryBackoff: 'exponential' as const,
	staleWhileRevalidate: true,
	fallbackOptions: [{ value: 'fb' }] as Opt[],
	loadingMinDuration: 0,
};
const p = new AutocompletePrompt<Opt>({ render: () => '', options: resolver, ...asyncOpts });
new AutocompletePrompt<Opt>({ render: () => '', options: zeroArg, retryBackoff: 'linear' });
const members: unknown[] = [p.loading, p.loadError, p.searchTooShort, p.retryCount, p.filteredOptions];
void members;
p.clearCache();
void autocomplete<string>({
	message: 'm',
	options: resolver,
	...asyncOpts,
	loadingMessage: 'Loading…',
	noResultsMessage: 'Nothing',
});
void autocompleteMultiselect<string>({
	message: 'm',
	options: resolver,
	...asyncOpts,
	loadingMessage: 'Loading…',
	noResultsMessage: 'Nothing',
});
EOF
cat >"$C" <<EOF
{ "extends": "./tsconfig.json", "compilerOptions": { "noUnusedLocals": false, "noUnusedParameters": false }, "include": [], "files": ["zz_guard_R59_types.ts"] }
EOF
[ -x "$APP/node_modules/.bin/tsc" ] || { echo "tsc not available"; exit 2; }
(cd "$APP" && timeout 240 node_modules/.bin/tsc -p zz_guard_R59_tsconfig.json --noEmit --pretty false) >"$GUARD_TMP/tsc.log" 2>&1
rc=$?
[ $rc -eq 124 ] && { echo "tsc timed out"; exit 2; }
errs=$(grep -E '^zz_guard_R59_types\.ts\(' "$GUARD_TMP/tsc.log")
if [ -n "$errs" ]; then
	echo "TypeScript rejects the async-options interface (options: async (search, {signal}) => ..., debounceMs, cacheResults, ..., loadingMessage, noResultsMessage; loading/loadError/searchTooShort/retryCount/clearCache):"
	echo "$errs" | sed 's/^zz_guard_R59_types\.ts//' | head -4 | cut -c1-260
	exit 1
fi
if [ $rc -ne 0 ] && ! grep -q 'error TS' "$GUARD_TMP/tsc.log"; then
	echo "tsc failed to run: $(head -3 "$GUARD_TMP/tsc.log" | tr '\n' ' ' | cut -c1-200)"
	exit 2
fi
exit 0
