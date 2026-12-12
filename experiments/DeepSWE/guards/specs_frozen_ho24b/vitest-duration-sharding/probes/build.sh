# source me: builds vitest packages (dist is gitignored) if not built yet
if [ ! -f /app/packages/vitest/dist/cli.js ]; then
  (cd /app && pnpm -r --filter "./packages/**" --filter "!@vitest/browser*" --filter "!@vitest/ui" --filter "!@vitest/coverage*" run build > ${GUARD_TMP:-/tmp}/build.log 2>&1)
fi
[ -f /app/packages/vitest/dist/cli.js ]
