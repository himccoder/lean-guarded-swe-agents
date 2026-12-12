import fs from "node:fs";
const [,, xmlPath, outPath] = process.argv;
const xml = fs.readFileSync(xmlPath, "utf8");
const ids = new Set();
const re = /<testcase\b([^>]*?)(\/>|>([\s\S]*?)<\/testcase>)/g;
let m;
const attr = (s, k) => { const r = new RegExp(k + '="([^"]*)"').exec(s); return r ? r[1] : ""; };
while ((m = re.exec(xml))) {
  const body = m[3] || "";
  if (/<(failure|error|skipped)\b/.test(body)) continue;
  const name = attr(m[1], "name"), cls = attr(m[1], "classname");
  ids.add(`${cls}::${name}`);
}
fs.writeFileSync(outPath, [...ids].sort().join("\n") + "\n");
console.log(ids.size + " passing tests");
