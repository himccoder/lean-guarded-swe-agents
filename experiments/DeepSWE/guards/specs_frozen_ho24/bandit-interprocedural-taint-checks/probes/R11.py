from lib import *
import json, subprocess, sys, os
env = dict(os.environ, PYTHONPATH=os.path.join(SHARED, "site"))
chk = subprocess.run([sys.executable, "-c", "from bandit.core.issue import Cwe;print(Cwe.SQL_INJECTION,Cwe.OS_COMMAND_INJECTION,Cwe.PATH_TRAVERSAL,Cwe.SSRF,Cwe.XSS)"],
                     cwd=TMP, env=env, capture_output=True, text=True)
if chk.returncode != 0:
    print("bandit.core.issue.Cwe has no SSRF constant (CWE.SSRF is required): " + chk.stderr.strip().splitlines()[-1][:150])
    sys.exit(1)
sql, osc, pt, ssrf, xss = map(int, chk.stdout.split())
code = '''
t = request.args.get("q")
sqlite3.connect(":memory:").execute("SELECT " + t)
os.system(t)
open(t)
requests.get(t)
render_template_string(t)
'''
want = {"B620": sql, "B621": osc, "B622": pt, "B623": ssrf, "B624": xss}
res = {r["test_id"]: r for r in scan(code) if r["test_id"] in want}
bad = []
for tid, cwe in want.items():
    r = res.get(tid)
    if r is None:
        bad.append("%s not reported" % tid); continue
    if r["issue_severity"] != "HIGH" or r["issue_confidence"] != "MEDIUM":
        bad.append("%s severity/confidence = %s/%s, expected HIGH/MEDIUM" % (tid, r["issue_severity"], r["issue_confidence"]))
    if r["issue_cwe"].get("id") != cwe:
        bad.append("%s CWE id = %s, expected %s (Cwe constant)" % (tid, r["issue_cwe"].get("id"), cwe))
if bad:
    print("Metadata of the new plugins on a file with one sink each is wrong:")
    for b in bad[:4]: print(" - " + b)
    sys.exit(1)
