import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
import subprocess
H = "from flask import request, render_template_string\nimport os, sqlite3, requests\nt = request.args.get('q')\ncursor = sqlite3.connect(':memory:').cursor()\n"
C = {
 "B620": ("SQL_INJECTION", "cursor.execute('SELECT ' + t)"),
 "B621": ("OS_COMMAND_INJECTION", "os.system('ls ' + t)"),
 "B622": ("PATH_TRAVERSAL", "open(t)"),
 "B623": ("SSRF", "requests.get(t)"),
 "B624": ("XSS", "render_template_string(t)"),
}
# Cwe constants are read in a subprocess that sees the working tree
r = subprocess.run([sys.executable, "-c",
    "from bandit.core.issue import Cwe;import json;print(json.dumps({k:getattr(Cwe,k,None) for k in ['SQL_INJECTION','OS_COMMAND_INJECTION','PATH_TRAVERSAL','SSRF','XSS']}))"],
    cwd=REPO, env=env(), capture_output=True, text=True)
import json
cwe = json.loads(r.stdout)
bad = []
if cwe["SSRF"] is None:
    bad.append("bandit.core.issue.Cwe has no SSRF constant (task: CWE.SSRF)")
res = scan({k.lower(): H + v[1] + "\n" for k, v in C.items()})
for tid, (cname, call) in C.items():
    its = hit(res, tid.lower(), tid)
    if not its:
        bad.append("%s: %s was not flagged by %s" % (tid, call, tid)); continue
    it = its[0]
    if it["issue_severity"] != "HIGH" or it["issue_confidence"] != "MEDIUM":
        bad.append("%s: expected severity HIGH confidence MEDIUM, got %s/%s" % (tid, it["issue_severity"], it["issue_confidence"]))
    want = cwe.get(cname)
    if want is not None and it["issue_cwe"]["id"] != want:
        bad.append("%s: expected CWE.%s (id %s), got CWE id %s" % (tid, cname, want, it["issue_cwe"]["id"]))
# selecting by test id works (-t)
r = subprocess.run([sys.executable, "-m", "bandit", "-f", "json", "-q", "-t", "B620", os.path.join(TMP, "cases1", "b620.py")],
    cwd=REPO, env=env(), capture_output=True, text=True)
try:
    ids = {i["test_id"] for i in json.loads(r.stdout)["results"]}
    if ids != {"B620"}:
        bad.append("bandit -t B620 reported test ids %s, expected only B620" % sorted(ids))
except Exception:
    print("bandit -t B620 produced no JSON"); sys.exit(2)
report(bad, 11, "plugin metadata (id, HIGH severity, MEDIUM confidence, CWE)")
