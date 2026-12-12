# Shared helper: run a vitest-based probe file (TypeScript, globals) against the working tree in /app.
# Usage: run_ts_probe /guard/probes/R1.test.ts
# Test names/messages starting with "NOINFO:" (thrown by the probe when it cannot build its scenario) => exit 2.
# Any other failed test => exit 1, printing the first failures. All pass => exit 0.
run_ts_probe() {
  local src="$1"
  local d="${GUARD_TMP:-/tmp/guard_tmp_$$}"
  mkdir -p "$d/p"
  cp "$src" "$d/p/probe.test.ts"
  cp /guard/probes/support.ts "$d/p/support.ts"
  cat > "$d/vitest.guard.config.mjs" <<CFG
export default {
  root: '/app',
  resolve: {
    alias: [
      { find: /^true-myth\$/, replacement: '/app/src/index.ts' },
      { find: /^true-myth\/(.*)\$/, replacement: '/app/src/\$1.ts' },
    ],
  },
  server: { fs: { strict: false } },
  test: { globals: true, dir: '$d/p', include: ['*.test.ts'], typecheck: { enabled: false }, coverage: { enabled: false }, testTimeout: 20000, watch: false },
};
CFG
  (cd /app && timeout 240 node_modules/.bin/vitest run --config "$d/vitest.guard.config.mjs" --reporter=json --outputFile="$d/out.json" >"$d/stdout.txt" 2>&1)
  local rc=$?
  if [ ! -s "$d/out.json" ]; then
    echo "probe could not run vitest (exit $rc): $(tail -c 600 "$d/stdout.txt" | tr '\n' ' ')"
    return 2
  fi
  node -e '
const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const bad = [], noinfo = [];
let total = 0;
for (const f of r.testResults) {
  if (f.status === "failed" && f.assertionResults.length === 0) { noinfo.push("probe file failed to load: " + String(f.message).slice(0, 400)); continue; }
  for (const t of f.assertionResults) {
    total++;
    if (t.status === "failed") {
      const msg = (t.failureMessages || []).join(" ").split("\n").filter(l => !/^\s+at /.test(l)).join(" ").replace(/^Error: /, "").replace(/\s+/g, " ").slice(0, 500);
      if (/NOINFO:/.test(msg)) noinfo.push(t.title + ": " + msg.replace(/.*NOINFO:/, "NOINFO:")); else bad.push(t.title + ": " + msg);
    }
  }
}
if (bad.length) { console.log(bad.slice(0, 4).join("\n")); process.exit(1); }
if (noinfo.length) { console.log(noinfo.slice(0, 3).join("\n")); process.exit(2); }
if (total === 0) { console.log("no tests ran"); process.exit(2); }
process.exit(0);
' "$d/out.json"
  return $?
}
