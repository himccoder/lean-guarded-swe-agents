import os, sys, sqlite3, tempfile, traceback
sys.path.insert(0, "/app")
import sqlite_utils
from sqlite_utils import Database

TMP = os.environ.get("GUARD_TMP") or tempfile.mkdtemp()

def fail(*lines):
    for l in lines[:5]:
        print(l)
    sys.exit(1)

def ok():
    sys.exit(0)

def err(e):
    # probe's own problem
    print("probe error:", repr(e)); traceback.print_exc(); sys.exit(2)

def exc_class(name):
    import sqlite_utils.db as d
    for mod in (d, sqlite_utils):
        c = getattr(mod, name, None)
        if c is not None:
            return c
    fail("exception class %s not found in sqlite_utils.db or sqlite_utils" % name)

def newdb(name="t.db"):
    p = os.path.join(TMP, name)
    if os.path.exists(p):
        os.remove(p)
    return p, Database(p)

def api(db, name):
    f = getattr(db, name, None)
    if f is None:
        fail("Database.%s does not exist" % name)
    return f

def fresh_rows(path, sql, args=()):
    c = sqlite3.connect(path)
    try:
        return c.execute(sql, args).fetchall()
    finally:
        c.close()

def schema(path, tables):
    c = sqlite3.connect(path)
    try:
        q = ",".join("?" * len(tables))
        return sorted(c.execute(
            "select type,name,tbl_name,sql from sqlite_master where tbl_name in (%s)" % q,
            list(tables)).fetchall(), key=lambda r: (r[0], r[1]))
    finally:
        c.close()

def raises(fn, cls):
    try:
        fn()
    except cls:
        return True
    except Exception as e:
        return "other:%r" % e
    return False
