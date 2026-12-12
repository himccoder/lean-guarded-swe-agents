import sys
sys.path.insert(0, "/guard/probes")
from lib import *
require_plugins(NEW_IDS)
H = "import os, sys\nimport subprocess\nimport requests\nfrom flask import request\nt = request.args.get('q')\nu = 'x' + t\n"
C = [
 ("os_as", "B621", "import os as o\nfrom flask import request\nt = request.args.get('q')\no.system('ls ' + t)\n"),
 ("os_from_as", "B621", "from os import system as run_it\nfrom flask import request\nt = request.args.get('q')\nrun_it('ls ' + t)\n"),
 ("os_popen_as", "B621", "import os as o\nfrom flask import request\nt = request.args.get('q')\no.popen('ls ' + t)\n"),
 ("sp_as", "B621", "import subprocess as sp\nfrom flask import request\nt = request.args.get('q')\nsp.run('ls ' + t, shell=True)\n"),
 ("sp_from_as", "B621", "from subprocess import Popen as P\nfrom flask import request\nt = request.args.get('q')\nP('ls ' + t, shell=True)\n"),
 ("sp_from", "B621", "from subprocess import call\nfrom flask import request\nt = request.args.get('q')\ncall('ls ' + t, shell=True)\n"),
 ("req_as", "B623", "import requests as r\nfrom flask import request\nt = request.args.get('q')\nr.get('http://h/' + t)\n"),
 ("req_from", "B623", "from requests import post\nfrom flask import request\nt = request.args.get('q')\npost('http://h/' + t)\n"),
 ("req_from_as", "B623", "from requests import get as fetch\nfrom flask import request\nt = request.args.get('q')\nfetch('http://h/' + t)\n"),
 ("urllib_from_as", "B623", "from urllib.request import urlopen as uo\nfrom flask import request\nt = request.args.get('q')\nuo('http://h/' + t)\n"),
 ("urllib_mod_as", "B623", "from urllib import request as ur\nfrom flask import request\nt = request.args.get('q')\nur.urlopen('http://h/' + t)\n"),
 ("urllib_import_as", "B623", "import urllib.request as ur\nfrom flask import request\nt = request.args.get('q')\nur.urlopen('http://h/' + t)\n"),
 ("rts_as", "B624", "from flask import render_template_string as rts, request\nt = request.args.get('q')\nrts('<p>' + t)\n"),
 ("rts_mod", "B624", "import flask\nfrom flask import request\nt = request.args.get('q')\nflask.render_template_string('<p>' + t)\n"),
 ("markup_as", "B624", "from markupsafe import Markup as M\nfrom flask import request\nt = request.args.get('q')\nM('<p>' + t)\n"),
 ("markup_mod_as", "B624", "import markupsafe as ms\nfrom flask import request\nt = request.args.get('q')\nms.Markup('<p>' + t)\n"),
 ("mkresp_as", "B624", "from flask import make_response as mr, request\nt = request.args.get('q')\nmr('<p>' + t)\n"),
]
bad = []
for tid in ["B621", "B623", "B624"]:
    sub = [(n, n + ": " + c.splitlines()[-1] + " (imports: " + "; ".join(c.splitlines()[:1]) + ")", c, True) for n, i, c in C if i == tid]
    res, b = run_cases(sub, tid)
    bad += b
report(bad, len(C), "sinks reached through import aliases")
