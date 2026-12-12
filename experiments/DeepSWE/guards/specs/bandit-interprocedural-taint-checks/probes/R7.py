import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
H = "from flask import request\nimport os, io, subprocess, requests, urllib.request, markupsafe, flask, sqlite3\nfrom markupsafe import Markup\nt = request.args.get('q')\ncursor = sqlite3.connect(':memory:').cursor()\n"
C = {
 "B620": [
  ("exec", "cursor.execute('SELECT ' + t)", True),
  ("execmany", "cursor.executemany('INSERT INTO a VALUES (' + t + ')', [])", True),
 ],
 "B621": [
  ("system", "os.system('ls ' + t)", True),
  ("popen", "os.popen('ls ' + t)", True),
  ("call", "subprocess.call('ls ' + t, shell=True)", True),
  ("run", "subprocess.run('ls ' + t, shell=True)", True),
  ("popen_sp", "subprocess.Popen('ls ' + t, shell=True)", True),
  ("call_noshell", "subprocess.call(['ls', t])", False),
  ("run_noshell", "subprocess.run(['ls', t])", False),
  ("popen_shellfalse", "subprocess.Popen(['ls', t], shell=False)", False),
 ],
 "B622": [
  ("open", "open(t)", True),
  ("open_mode", "open(t, 'w')", True),
  ("io_open", "io.open(t)", False),
  ("os_open", "os.open(t, os.O_RDONLY)", False),
 ],
 "B623": [
  ("get", "requests.get(t)", True),
  ("post", "requests.post(t)", True),
  ("urlopen", "urllib.request.urlopen(t)", True),
 ],
 "B624": [
  ("rts", "flask.render_template_string(t)", True),
  ("markup", "markupsafe.Markup(t)", True),
  ("markup_from", "Markup(t)", True),
  ("make_response", "flask.make_response(t)", True),
 ],
}
bad = []; n = 0
for tid, lst in C.items():
    cases = [(tid.lower() + "_" + a, b.replace("\n", "; "), H + b + "\n", w) for a, b, w in lst]
    # a negative case only counts if the plugin fires on this file's positives
    res, b = run_cases(cases, tid)
    pos_ok = any(hit(res, c[0], tid) for c in cases if c[3])
    if not pos_ok:
        bad += b; n += len(cases); continue
    bad += b; n += len(cases)
report(bad, n, "sink coverage per plugin")
