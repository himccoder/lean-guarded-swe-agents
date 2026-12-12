import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
H = "from flask import request\nimport os, sys, flask, requests, sqlite3\ncursor = sqlite3.connect(':memory:').cursor()\n"
C = [
 ("sql_param_to_sink", "B620", "def run(q):\n    cursor.execute(q)\nrun(request.args.get('q'))\n"),
 ("shell_param_to_sink", "B621", "def run(c):\n    os.system('ls ' + c)\nrun(sys.argv[1])\n"),
 ("nested_param_to_sink", "B620", "def outer():\n    def run(q):\n        cursor.execute('SELECT ' + q)\n    run(input())\nouter()\n"),
 ("path_param_to_sink", "B622", "def read(p):\n    return open(p).read()\nread(os.environ['P'])\n"),
]
bad = []
for tid in sorted({c[1] for c in C}):
    cs = [(n, n, H + code, True) for n, i, code in C if i == tid]
    res, b = run_cases(cs, tid)
    bad += b
report(bad, len(C), "tainted argument reaching a sink inside the called function (somewhere in the file)")
