import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(["B620"])
SRCS = {
 "args_get": "request.args.get('q')", "args_sub": "request.args['q']",
 "form_get": "request.form.get('q')", "form_sub": "request.form['q']",
 "cook_get": "request.cookies.get('q')", "cook_sub": "request.cookies['q']",
 "argv": "sys.argv[1]", "input": "input()",
 "env_get": "os.environ.get('Q')", "env_sub": "os.environ['Q']",
}
cases = []
for k, s in SRCS.items():
    cases.append(("%s_var" % k, "v = %s; cursor.execute(v)" % s,
        SQL + "v = %s\ncursor.execute(v)\n" % s, True))
    cases.append(("%s_inline" % k, "cursor.execute(%s)" % s,
        SQL + "cursor.execute(%s)\n" % s, True))
    cases.append(("%s_func" % k, "inside a function: v = %s; cursor.execute(v)" % s,
        SQL + "def view():\n    v = %s\n    cursor.execute(v)\n" % s, True))
res, bad = run_cases(cases, "B620")
report(bad, len(cases), "user-input sources reaching cursor.execute")
