import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
H = "from flask import request\nimport os, sys, flask, requests, sqlite3, subprocess, markupsafe\nfrom markupsafe import Markup\ncursor = sqlite3.connect(':memory:').cursor()\n"
C = {
 "literals": "cursor.execute('SELECT 1')\nos.system('ls')\nos.popen('ls')\nopen('a.txt')\nrequests.get('http://example.com/')\nflask.render_template_string('<p>hi</p>')\nMarkup('<b>x</b>')\nflask.make_response('ok')\nsubprocess.run('ls', shell=True)\n",
 "const_vars": "q = 'SELECT ' + '1'\ncursor.execute(q)\nx = 'a'\nos.system(f'echo {x}')\np = '/etc/%s' % 'hosts'\nopen(p)\nu = 'http://h/{}'.format('x')\nrequests.post(u)\n",
 "other_calls": "x = os.getcwd()\nopen(x)\ny = os.path.join('a', 'b')\nopen(y)\nz = compute_something()\ncursor.execute(z)\nos.system(z)\nflask.make_response(z)\n",
 "untainted_param": "def f(p):\n    cursor.execute('SELECT ' + p)\n    os.system(p)\n    open(p)\n",
 "const_call_site": "def build(x):\n    return 'SELECT ' + x\ncursor.execute(build('abc'))\ndef mk(x):\n    return x + '.txt'\nopen(mk('a'))\n",
}
H2 = H
cases = [(k, k, H + v, False) for k, v in C.items()]
res = scan({c[0]: c[2] for c in cases})
bad = []
for c in cases:
    for tid in NEW_IDS:
        h = hit(res, c[0], tid)
        if h:
            bad.append("%s: %s reported on constant/untainted data (line %s: %s)" % (c[0], tid, h[0]["line_number"], h[0]["code"].strip().splitlines()[-1][:80]))
report(bad, len(cases), "false positives on untainted data")
