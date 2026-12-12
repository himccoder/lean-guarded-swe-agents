cd /app || exit 2
BASE=82a0888cb2c87a6123e05424b528f8e8c9b3e426
git cat-file -e "$BASE" 2>/dev/null || { echo "base commit not found"; exit 2; }
cat > "$GUARD_TMP/deps.js" <<'JS'
const { execSync } = require('child_process');
const base = process.argv[2];
const files = ['package.json', 'packages/happy-dom/package.json'];
const keys = ['dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies'];
const msgs = [];
for (const f of files) {
  let old = {};
  try { old = JSON.parse(execSync(`git show ${base}:${f}`, { encoding: 'utf8' })); } catch { continue; }
  const cur = JSON.parse(require('fs').readFileSync(f, 'utf8'));
  for (const k of keys) for (const n of Object.keys(cur[k] || {})) if (!(old[k] || {})[n]) msgs.push(`${f}: new ${k} entry "${n}"`);
}
if (msgs.length) { console.log('No new dependencies are allowed, but: ' + msgs.join('; ')); process.exit(1); }
JS
node "$GUARD_TMP/deps.js" "$BASE"
rc=$?
[ $rc -le 1 ] && exit $rc || exit 2
