import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(["B620"])
T = "request.args.get('q')"
BODIES = {
 "concat_right": "q = 'SELECT * FROM t WHERE a = ' + t\ncursor.execute(q)",
 "concat_left": "q = t + ' LIMIT 1'\ncursor.execute(q)",
 "fstring": "q = f'SELECT * FROM t WHERE a = {t}'\ncursor.execute(q)",
 "percent": "q = 'SELECT * FROM t WHERE a = %s' % t\ncursor.execute(q)",
 "percent_tuple": "q = 'SELECT * FROM t WHERE a = %s AND b = %s' % (t, 1)\ncursor.execute(q)",
 "format": "q = 'SELECT * FROM t WHERE a = {}'.format(t)\ncursor.execute(q)",
 "format_kw": "q = 'SELECT * FROM t WHERE a = {x}'.format(x=t)\ncursor.execute(q)",
 "augassign": "q = 'SELECT * FROM t WHERE a = '\nq += t\ncursor.execute(q)",
 "walrus": "if (q := 'SELECT * FROM t WHERE a = ' + t):\n    cursor.execute(q)",
 "walrus_inline": "cursor.execute((q := 'SELECT ' + t))",
 "hops": "a = t\nb = a\nc = b\nd = c + ' x'\ncursor.execute(d)",
 "mixed": "p = 'SELECT {} FROM t'.format(t)\nq = f'{p} WHERE x = ' + 'a'\ncursor.execute(q)",
}
cases = []
for k, b in BODIES.items():
    body = "t = %s\n%s\n" % (T, b)
    cases.append((k, b.replace("\n", "; "), SQL + body, True))
    cases.append((k + "_fn", "inside function: " + b.replace("\n", "; "),
        SQL + "def view():\n" + "".join("    " + l + "\n" for l in body.splitlines()), True))
res, bad = run_cases(cases, "B620")
report(bad, len(cases), "taint propagation into cursor.execute")
