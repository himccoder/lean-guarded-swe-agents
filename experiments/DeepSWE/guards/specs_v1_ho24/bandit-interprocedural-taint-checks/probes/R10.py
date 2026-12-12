from lib import *
H = None
def case(code): return code
pos = {
 "import-as-subprocess": ('import subprocess as sp\nimport sys\nv = sys.argv[1]\nsp.run(v, shell=True)\n', "B621"),
 "from-os-import-as": ('from os import system as sh\nimport sys\nv = sys.argv[1]\nsh(v)\n', "B621"),
 "from-subprocess-Popen-as": ('from subprocess import Popen as P\nimport sys\nv = sys.argv[1]\nP(v, shell=True)\n', "B621"),
 "import-requests-as": ('import requests as r\nimport sys\nv = sys.argv[1]\nr.get(v)\n', "B623"),
 "from-urllib-urlopen-as": ('from urllib.request import urlopen as uo\nimport sys\nv = sys.argv[1]\nuo(v)\n', "B623"),
 "from-flask-as": ('from flask import make_response as mr\nimport sys\nv = sys.argv[1]\nmr(v)\n', "B624"),
 "import-os-as": ('import os as o\nimport sys\nv = sys.argv[1]\no.system(v)\n', "B621"),
}
def mk(code, header=False): return code
import lib
orig = lib.scan
def noheader(code, header=True, extra_args=()): return orig(code, header=False)
lib.scan = noheader
run_cases(pos, {})
