import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
H = "from flask import request\nimport os, sys, flask, requests, sqlite3\ncursor = sqlite3.connect(':memory:').cursor()\n"
SINKS = {
 "B620": "cursor.execute(%s)", "B621": "os.system(%s)", "B622": "open(%s)",
 "B623": "requests.get(%s)", "B624": "flask.render_template_string(%s)",
}
SRCS = ["input()", "sys.argv[1]", "os.environ['X']", "request.form['x']", "request.cookies.get('c')"]
bad = []; n = 0
for ti, (tid, sink) in enumerate(SINKS.items()):
    cases = []
    flows = {
      "var": lambda s: "v = %s\n%s\n" % (s, sink % "v"),
      "fstr_hops": lambda s: "a = %s\nb = a\nv = f'x{b}'\n%s\n" % (s, sink % "v"),
      "call": lambda s: "def mk(x):\n    return x + '/y'\nv = mk(%s)\n%s\n" % (s, sink % "v"),
      "nested": lambda s: "def outer():\n    def inner():\n        return %s\n    %s\nouter()\n" % (s, sink % "inner()"),
      "percent_aug": lambda s: "v = 'p/'\nv += '%%s' %% %s\n%s\n" % (s, sink % "v"),
    }
    for fi, (fname, f) in enumerate(flows.items()):
        src = SRCS[(ti + fi) % len(SRCS)]
        cases.append(("%s_%s" % (tid.lower(), fname), "%s via %s from %s" % (tid, fname, src), H + f(src), True))
    res, b = run_cases(cases, tid)
    bad += b; n += len(cases)
report(bad, n, "every plugin x propagation form x source")
