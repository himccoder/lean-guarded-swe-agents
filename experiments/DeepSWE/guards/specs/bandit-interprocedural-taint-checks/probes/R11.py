import sys
sys.path.insert(0, "/guard/probes")
from lib import *
import subprocess, json
H = "import os, subprocess, markupsafe, sqlite3\n"
C = [
 ("b608", "B608", H + "def f(identifier):\n    query = \"SELECT * FROM foo WHERE id = '%s'\" % identifier\n    return query\n"),
 ("b602", "B602", H + "def f(cmd):\n    subprocess.Popen(cmd, shell=True)\n"),
 ("b605", "B605", H + "def f(name):\n    os.system('ls ' + name)\n"),
 ("b101", "B101", H + "def f(x):\n    assert x\n"),
 ("b704", "B704", H + "def f(c):\n    return markupsafe.Markup(f'<b>{c}</b>')\n"),
]
res = scan({c[0]: c[2] for c in C})
bad = [("%s: existing plugin %s no longer reports on its usual example" % (n, tid)) for n, tid, _ in C if not hit(res, n, tid)]
r = subprocess.run([sys.executable, "-c",
    "from bandit.core.issue import Cwe;print([Cwe.PATH_TRAVERSAL,Cwe.OS_COMMAND_INJECTION,Cwe.XSS,Cwe.SQL_INJECTION,Cwe.CODE_INJECTION])"],
    cwd=REPO, env=env(), capture_output=True, text=True)
if r.stdout.strip() != "[22, 78, 79, 89, 94]":
    bad.append("existing Cwe constants changed: %s" % r.stdout.strip()[:100])
j = [i for i in res["b608"] if i["test_id"] == "B608"]
if j and j[0]["issue_cwe"]["id"] != 89:
    bad.append("B608 CWE changed from 89 to %s" % j[0]["issue_cwe"]["id"])
report(bad, len(C) + 2, "existing behavior preserved")
