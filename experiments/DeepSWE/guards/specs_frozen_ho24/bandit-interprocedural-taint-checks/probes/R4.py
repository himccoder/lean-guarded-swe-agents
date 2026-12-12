from lib import *
S = 't = request.args.get("id")\n'
pos = {
 "execute-concat": (S + 'cur = sqlite3.connect(":memory:").cursor()\ncur.execute("SELECT * FROM t WHERE id=" + t)\n', "B620"),
 "execute-var": (S + 'q = f"x {t}"\nconn = sqlite3.connect(":memory:")\nconn.execute(q)\n', "B620"),
 "executemany": (S + 'cur = sqlite3.connect(":memory:").cursor()\ncur.executemany("INSERT INTO t VALUES (" + t + ")", [])\n', "B620"),
 "tainted-query-with-params": (S + 'cur = sqlite3.connect(":memory:").cursor()\ncur.execute("SELECT * FROM t WHERE a=" + t + " AND b=?", (1,))\n', "B620"),
}
neg = {
 "param-only": (S + 'cur = sqlite3.connect(":memory:").cursor()\ncur.execute("SELECT * FROM t WHERE id=?", (t,))\n', "B620"),
 "param-var": (S + 'cur = sqlite3.connect(":memory:").cursor()\nparams = (t,)\nq = "SELECT * FROM t WHERE id=?"\ncur.execute(q, params)\n', "B620"),
 "executemany-param": (S + 'cur = sqlite3.connect(":memory:").cursor()\ncur.executemany("INSERT INTO t VALUES (?)", [(t,)])\n', "B620"),
 "const-query": ('cur = sqlite3.connect(":memory:").cursor()\ncur.execute("SELECT 1")\n', "B620"),
 "non-sink-call": (S + 'print("SELECT " + t)\n', None),
}
run_cases(pos, neg)
