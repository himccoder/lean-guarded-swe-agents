import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
# (name, plugin, safe_code, tainted_control_code)  control = same sink without the sanitizer
P = "from flask import request\nimport os, sys, shlex, subprocess, sqlite3, requests\nimport markupsafe, flask\nconn = sqlite3.connect(':memory:')\ncursor = conn.cursor()\nt = request.args.get('q')\n"
S = [
 ("param_tuple", "B620", "cursor.execute('SELECT * FROM t WHERE a = ?', (t,))", "cursor.execute('SELECT * FROM t WHERE a = ' + t)"),
 ("param_list", "B620", "cursor.execute('SELECT * FROM t WHERE a = %s', [t])", "cursor.execute('SELECT * FROM t WHERE a = %s' % t)"),
 ("param_many", "B620", "cursor.executemany('INSERT INTO t VALUES (?)', [(t,)])", "cursor.executemany('INSERT INTO t VALUES (' + t + ')', [])"),
 ("param_var", "B620", "q = 'SELECT * FROM t WHERE a = ?'\nparams = (t,)\ncursor.execute(q, params)", "q = 'SELECT * FROM t WHERE a = ' + t\ncursor.execute(q, ())"),
 ("int_direct", "B620", "cursor.execute('SELECT * FROM t WHERE a = ' + str(int(t)))", "cursor.execute('SELECT * FROM t WHERE a = ' + t)"),
 ("int_var", "B620", "n = int(t)\ncursor.execute(f'SELECT * FROM t WHERE a = {n}')", "n = t\ncursor.execute(f'SELECT * FROM t WHERE a = {n}')"),
 ("shlex_quote", "B621", "os.system('ls ' + shlex.quote(t))", "os.system('ls ' + t)"),
 ("shlex_quote_from", "B621", "from shlex import quote\nsubprocess.run('ls ' + quote(t), shell=True)", "subprocess.run('ls ' + t, shell=True)"),
 ("shlex_quote_var", "B621", "d = shlex.quote(t)\nos.popen(f'ls {d}')", "d = t\nos.popen(f'ls {d}')"),
 ("basename", "B622", "open(os.path.basename(t))", "open(t)"),
 ("basename_var", "B622", "f = os.path.basename(t)\nopen('/srv/' + f)", "f = t\nopen('/srv/' + f)"),
 ("flask_escape", "B624", "from flask import escape\nflask.make_response(escape(t))", "flask.make_response(t)"),
 ("flask_escape_mod", "B624", "flask.render_template_string('<p>' + flask.escape(t))", "flask.render_template_string('<p>' + t)"),
 ("markupsafe_escape", "B624", "flask.render_template_string(markupsafe.escape(t))", "flask.render_template_string(t)"),
 ("markupsafe_escape_from", "B624", "from markupsafe import escape\nflask.make_response('<p>' + escape(t))", "flask.make_response('<p>' + t)"),
]
bad = []
n = 0
for tid in ["B620", "B621", "B622", "B624"]:
    cases = []
    for name, pl, safe, ctl in S:
        if pl != tid: continue
        cases.append((name + "_safe", name + " sanitized: " + safe.replace("\n", "; "), P + safe + "\n", False))
        cases.append((name + "_ctl", name + " control", P + ctl + "\n", True))
    res = scan({c[0]: c[2] for c in cases})
    for c in cases:
        got = bool(hit(res, c[0], tid))
        if c[0].endswith("_ctl") and not got:
            print("control (unsanitized) case not flagged, cannot judge: " + c[1])
            sys.exit(2)
    for c in cases:
        n += 1
        if c[0].endswith("_safe") and hit(res, c[0], tid):
            bad.append("%s: %s -> expected no %s finding, got one" % (c[0], c[1], tid))
# combination: one argument sanitized, another raw -> still flagged
mix = [("mix_sql", "B620", P + "cursor.execute('SELECT ' + str(int(t)) + request.args.get('z'))\n"),
       ("mix_shell", "B621", P + "os.system('ls ' + shlex.quote(t) + request.args.get('z'))\n")]
for tid in ["B620", "B621"]:
    cs = [(m[0], "sanitized part + raw user input", m[2], True) for m in mix if m[1] == tid]
    res, b = run_cases(cs, tid)
    bad += b; n += len(cs)
report(bad, n, "safe sanitizers / parameterized queries")
