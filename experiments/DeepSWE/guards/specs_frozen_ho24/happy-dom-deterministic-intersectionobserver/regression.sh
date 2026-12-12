cd /app/packages/happy-dom || exit 2
OUT="$1"
timeout 850 npx vitest run test/intersection-observer test/window test/nodes/element test/resize-observer test/mutation-observer --reporter=json --outputFile="$GUARD_TMP/reg.json" > "$GUARD_TMP/reg.log" 2>&1
[ -f "$GUARD_TMP/reg.json" ] || { tail -5 "$GUARD_TMP/reg.log"; exit 2; }
node -e '
const j=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
const out=[];
for(const f of j.testResults){const n=f.name.replace(/^.*\/packages\/happy-dom\//,"");
 for(const a of f.assertionResults) if(a.status==="passed") out.push(n+"::"+a.fullName);}
require("fs").writeFileSync(process.argv[2],out.join("\n")+"\n");
' "$GUARD_TMP/reg.json" "$OUT" || exit 2
exit 0
