#!/bin/bash
# Shared probe runner: copies probes/t/<ID>.test.ts + probes/lib/h.ts into $GUARD_TMP and runs it with the
# image's vitest against the repo SOURCE (@clack/core and @clack/prompts are aliased to packages/*/src, so no
# build output is needed or written). Nothing is written inside /app (vite cache goes to $GUARD_TMP too).
# Exit: 0 all checks pass, 1 a check failed (requirement violated / interface missing), 2 harness problem.
run_vt() {
	local id=$1
	local T=${GUARD_TMP:-/tmp/guard_tmp_$id}
	mkdir -p "$T"
	if [ ! -x /app/packages/prompts/node_modules/.bin/vitest ]; then
		echo "probe harness: /app/packages/prompts/node_modules/.bin/vitest not found"
		exit 2
	fi
	cp /guard/probes/lib/h.ts "$T/h.ts"
	cp "/guard/probes/t/$id.test.ts" "$T/$id.test.ts"
	ln -sfn /app/packages/prompts/node_modules "$T/node_modules"
	rm -f "$T/report.json"
	cat > "$T/vitest.config.mjs" <<CFG
export default {
	root: '$T',
	cacheDir: '$T/.vite-cache',
	resolve: {
		alias: [
			{ find: /^@clack\/core$/, replacement: '/app/packages/core/src/index.ts' },
			{ find: /^@clack\/prompts$/, replacement: '/app/packages/prompts/src/index.ts' },
		],
	},
	server: { fs: { strict: false } },
	test: {
		include: ['$id.test.ts'],
		testTimeout: 30000,
		hookTimeout: 30000,
		pool: 'forks',
		cache: false,
		env: { FORCE_COLOR: '0', NO_COLOR: '1' },
		dangerouslyIgnoreUnhandledErrors: true,
	},
};
CFG
	(cd "$T" && timeout 240 /app/packages/prompts/node_modules/.bin/vitest run --config "$T/vitest.config.mjs" \
		--reporter=json --outputFile="$T/report.json" >"$T/vitest.log" 2>&1)
	local rc=$?
	node /guard/probes/lib/report.mjs "$T/report.json" "$T/vitest.log" "$rc"
}
