#!/bin/bash
cd /app || exit 2
BASE=82a0888cb2c87a6123e05424b528f8e8c9b3e426
git cat-file -e $BASE 2>/dev/null || { echo "base commit not available"; exit 2; }
node -e '
const {execSync}=require("child_process");
let bad=[];
for (const f of ["package.json","packages/happy-dom/package.json"]) {
  let b; try{ b=JSON.parse(execSync("git show '$BASE':"+f,{encoding:"utf8"})); }catch(e){ continue; }
  const c=JSON.parse(require("fs").readFileSync(f,"utf8"));
  for (const k of ["dependencies","devDependencies","peerDependencies","optionalDependencies"]) {
    const bb=b[k]||{}, cc=c[k]||{};
    for (const n of Object.keys(cc)) if(!(n in bb)) bad.push(f+" "+k+": added "+n);
  }
}
if(bad.length){console.log("new dependencies added: "+bad.join("; "));process.exit(1);}
'
