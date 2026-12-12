from lib import *
# existing plugins must keep working alongside the new ones; new ones must respect test selection
code = '''
import os, sqlite3, subprocess, sys, hashlib
t = sys.argv[1]
os.system("ls " + t)
sqlite3.connect(":memory:").execute("SELECT * FROM t WHERE id=" + t)
subprocess.call("ls -l", shell=True)
hashlib.md5(b"x")
q = "SELECT * FROM t WHERE id=%s" % "5"
'''
base = ids(scan(code, header=False))
need = {"B605", "B608", "B602", "B324"}
miss = need - base
if miss:
    print("Existing checks stopped reporting on a file that used to trigger them: missing %s, got %s" % (sorted(miss), sorted(base)))
    sys.exit(1)
only = ids(scan(code, header=False, extra_args=("-t", "B621")))
if only != {"B621"}:
    print("bandit -t B621 should report only B621 findings on a file with a tainted os.system call, got %s" % sorted(only))
    sys.exit(1)
skip = ids(scan(code, header=False, extra_args=("-s", "B621,B620")))
if skip & {"B620", "B621"}:
    print("bandit -s B621,B620 still reports %s" % sorted(skip & {"B620", "B621"}))
    sys.exit(1)
nosec = ids(scan('import os, sys\nt = sys.argv[1]\nos.system("ls " + t)  # nosec\n', header=False))
if nosec & NEW:
    print("a '# nosec' comment on the sink line should suppress B621, got %s" % sorted(nosec & NEW))
    sys.exit(1)
