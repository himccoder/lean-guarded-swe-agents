import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(["B620"])
T = "request.args.get('q')"
C = {
 "call_build": "def build(x):\n    return 'SELECT * FROM t WHERE a = ' + x\ncursor.execute(build(%s))" % T,
 "call_var": "def build(x):\n    return 'SELECT * FROM t WHERE a = ' + x\nq = build(%s)\ncursor.execute(q)" % T,
 "call_ident": "def ident(x):\n    return x\nq = ident(%s)\ncursor.execute(q)" % T,
 "call_kwarg": "def build(x):\n    return f'SELECT {x}'\ncursor.execute(build(x=%s))" % T,
 "call_chain": "def inner(x):\n    return 'SELECT ' + x\ndef outer(y):\n    return inner(y)\ncursor.execute(outer(%s))" % T,
 "call_source_inside": "def get_q():\n    return %s\ncursor.execute('SELECT ' + get_q())" % T,
 "nested_closure_var": "def outer():\n    q = %s\n    def inner():\n        return 'SELECT ' + q\n    cursor.execute(inner())\nouter()" % T,
 "nested_returns_source": "def outer():\n    def inner():\n        return %s\n    cursor.execute('SELECT ' + inner())\nouter()" % T,
 "nested_param": "def outer():\n    def esc(x):\n        return 'SELECT ' + x\n    cursor.execute(esc(%s))\nouter()" % T,
 "nested_two_levels": "def a():\n    def b():\n        def c():\n            return %s\n        return c()\n    cursor.execute('SELECT ' + b())\na()" % T,
}
cases = [(k, v.replace("\n", "; "), SQL + v + "\n", True) for k, v in C.items()]
res, bad = run_cases(cases, "B620")
report(bad, len(cases), "taint through calls / nested functions")
